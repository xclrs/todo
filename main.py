from typing import Annotated

from datetime import datetime, UTC, timedelta

from fastapi import FastAPI, status, Depends, HTTPException, Query, BackgroundTasks
from fastapi.security import OAuth2PasswordRequestForm
from schemas import TaskResponse, TaskUpdate, UserCreate, UserPrivate, UserUpdate, UserPublic, Token, TaskCreate, TaskStatus, TaskSort, ResetPasswordRequest, ChangePasswordRequest, ForgotPasswordRequest, AddWatcherRequest

from sqlalchemy import select, func, or_
from sqlalchemy import delete as sql_delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
import models


from auth import get_password_hash, verify_password, create_access_token, CurrentUser, generate_reset_token, hash_reset_token
from email_utils import send_password_reset_email

from config import settings


app = FastAPI()


@app.get("/healthz")
async def health():
    return {"status": "ok"}


@app.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
   new_task = models.Task(
       subject=task.subject,
       content=task.content,
       status=task.status,
       deadline=task.deadline,
       user_id=current_user.id
   ) 

   db.add(new_task)
   await db.commit()
   await db.refresh(new_task, attribute_names=["author", "watchers"])

   return new_task



@app.post("/tasks/{task_id}/watchers", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def add_watcher_to_task(task_id: int, request_data: AddWatcherRequest, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):

    # check authorization ! 
    result = await db.execute(select(models.Task).options(selectinload(models.Task.watchers)).where(models.Task.id == task_id))
    task = result.scalars().first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )


    if task.user_id != current_user.id: 
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to add watcher to this task"
        )

    result = await db.execute(select(models.User).where(models.User.id == request_data.user_id))
    watcher = result.scalars().first()

    if not watcher:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="There is no user with this id"
        )
    
    if current_user.id == watcher.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cant add yourself as watcher ;)"
        )


    try:
        task.watchers.append(watcher)
        await db.commit()
        await db.refresh(task)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="this user is already in the watcher of this task"
        )
    
    return watcher 



@app.get("/tasks/{task_id}/watchers", response_model=list[UserPublic])
async def get_watchers(task_id: int, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Task).options(selectinload(models.Task.watchers)).where(models.Task.id == task_id))
    task = result.scalars().first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )


    if task.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are Not autorized to watch the watchers"
        )    


    return task.watchers 
    


@app.delete("/tasks/{task_id}/watchers/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_watcher(task_id: int, user_id: int, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Task).options(selectinload(models.Task.watchers)).where(models.Task.id == task_id))
    task = result.scalars().first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    if task.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are Not autorized to delete a watcher."
        )    


    result = await db.execute(select(models.User).where(models.User.id == user_id))
    watcher = result.scalars().first()

    if watcher not in task.watchers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="NO watcher found with this id."
        )
        
    task.watchers.remove(watcher)
    await db.commit()

    return{"message": "watcher successfully deleted."}



@app.get("/tasks", response_model=list[TaskResponse])
async def get_user_tasks(
    current_user: CurrentUser, 
    db: Annotated[AsyncSession, Depends(get_db)], 
    task_status: TaskStatus | None = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = settings.task_per_page,
    sort_by: TaskSort | None = None,
    search: str | None = None,
    ):

    query = select(models.Task).where(models.Task.user_id == current_user.id)


    if task_status:
        query = query.where(models.Task.status == task_status)

    if search:
        search_term = f"%{search}%"
        query = query.filter(or_(models.Task.subject.ilike(search_term), models.Task.content.ilike(search_term)))

    if sort_by:
        if sort_by == TaskSort.created_at:
            query = query.order_by(models.Task.created_at.desc())
        elif sort_by == TaskSort.deadline:
            query = query.order_by(models.Task.deadline.desc())


    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query.options(selectinload(models.Task.author), selectinload(models.Task.watchers))) 
    tasks = result.scalars().all()

    
    return tasks



    



#TODO admin role should get all the task not a normal user
@app.get("/admin/tasks", response_model=list[TaskResponse])
async def get_tasks(db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Task).options(selectinload(models.Task.author)))
    tasks = result.scalars().all()

    return tasks

# i think we dont need this anymore
@app.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Task).options(selectinload(models.Task.author)).where(models.Task.id == task_id))
    task = result.scalars().first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    return task


@app.patch("/tasks/{task_id}", response_model=TaskResponse)
async def update_task(update_data: TaskUpdate, task_id: int, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Task).where(models.Task.id == task_id))
    task_update = result.scalars().first()

    if not task_update:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    if current_user.id != task_update.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this task"
        )

    if update_data.subject is not None:
        task_update.subject = update_data.subject
    if update_data.content is not None:
        task_update.content = update_data.content
    if update_data.deadline is not None:
        task_update.deadline = update_data.deadline
    if update_data.status is not None:
        task_update.status = update_data.status
    
    #task_update.updated_at = datetime.now(UTC)
    

    await db.commit()
    await db.refresh(task_update, attribute_names=["author"])
    return task_update



@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Task).where(models.Task.id == task_id))
    task = result.scalars().first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    if current_user.id != task.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this task"
        )

    await db.delete(task)
    await db.commit()


# Users

@app.post("/users", response_model=UserPrivate, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(func.lower(models.User.username) == user.username.lower()))
    existing_user = result.scalars().first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already exists"
        )

    result = await db.execute(select(models.User).where(func.lower(models.User.email) == user.email))
    existing_email = result.scalars().first()

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already exists"
        )

    new_user = models.User(
        username=user.username,
        email=user.email.lower(),
        password_hash=get_password_hash(user.password),
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return new_user



@app.post("/users/token", response_model=Token)
async def login_for_access_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(func.lower(models.User.email) == form_data.username.lower()))
    user = result.scalars().first()

    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Create access token with user id as subject
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token({'sub': str(user.id)}, expires_delta=access_token_expires)

    return Token(access_token=access_token, token_type="bearer")


@app.get("/users/me", response_model=UserPrivate)
async def get_current_user(current_user: CurrentUser):
    return current_user


@app.patch("/users/{user_id}", response_model=UserPrivate)
async def update_user(user_id:int, user_update: UserUpdate, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this user"
        )

    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    if(user_update.username is not None 
       and user.username.lower() != user_update.username.lower()):
       result = await db.execute(select(models.User).where(func.lower(models.User.username) == user_update.username.lower()))
       existing_user = result.scalars().first()

       if existing_user:
           raise HTTPException(
               status_code=status.HTTP_400_BAD_REQUEST,
               detail="Username is already exists"
           )
        
    if(user_update.email is not None
       and user_update.email.lower() != user.email.lower()):
       result = await db.execute(select(models.User).where(func.lower(models.User.email) == user_update.email.lower()))
       existing_email = result.scalars().first()

       if existing_email:
           raise HTTPException(
               status_code=status.HTTP_400_BAD_REQUEST,
               detail="Email already registered"
           )

    if user_update.username is not None:
        user.username = user_update.username
    if user_update.email is not None:
        user.email = user_update.email.lower() 
    
    await db.commit()
    await db.refresh(user)
    return user


@app.post("/users/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(request_data: ForgotPasswordRequest, background_tasks: BackgroundTasks, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(func.lower(models.User.email) == request_data.email.lower()))
    user = result.scalars().first()

    if user:
        await db.execute(sql_delete(models.PasswordResetToken).where(models.PasswordResetToken.user_id == user.id))
    
    token = generate_reset_token()
    token_hash = hash_reset_token(token)
    expire_at = datetime.now(UTC) + timedelta(minutes=settings.reset_token_expire_minutes)

    reset_token = models.PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expire_at=expire_at
    )

    db.add(reset_token)
    await db.commit()

    background_tasks.add_task(
        send_password_reset_email,
        to_email=user.email,
        username=user.username,
        token=token
    )

    return {"message": "If an account exists with this email, you will receive password reset instructions."}


@app.post("/users/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(request_data: ResetPasswordRequest, db: Annotated[AsyncSession, Depends(get_db)]):
    token_hash = hash_reset_token(request_data.token)

    result = await db.execute(select(models.PasswordResetToken).where(models.PasswordResetToken.token_hash == token_hash))
    reset_token = result.scalars().first()

    if not reset_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expire reset token"
        )

    
    if reset_token.expire_at < datetime.now(UTC):
        await db.execute(sql_delete(reset_token))
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expire reset token"
        )

    result = await db.execute(select(models.User).where(models.User.id == token_hash))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expire reset token"
        )
    
    user.password_hash = get_password_hash(request_data.new_password)

    await db.execute(sql_delete(models.PasswordResetToken).where(models.PasswordResetToken.user_id == user.id))

    await db.commit()

    return {"message": "Password reset successfully. You can now log in with your new password."}



@app.patch("/users/me/password", status_code=status.HTTP_200_OK)
async def chage_password(password_data: ChangePasswordRequest, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    if not verify_password(password_data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is Incorrect"
        )

    current_user.password_hash = get_password_hash(password_data.new_password)

    await db.execute(sql_delete(models.PasswordResetToken).where(models.PasswordResetToken.user_id == current_user.id))

    await db.commit()

    return {"message": "Password change successfully"}

        



@app.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this user"
        )

    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    await db.delete(user)
    await db.commit()



