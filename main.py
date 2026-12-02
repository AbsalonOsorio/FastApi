import hmac
import os
from typing import Optional

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from user_jwt import createToken, validateToken

from bd.database import Base, Session, engine
from models.movie import Movie as ModelMovie

load_dotenv()

app = FastAPI(
    title='Aprendiendo FastAPi',
    description='Una api en los primeros pasos',
    version='0.0.1'
)

default_cors_origins = [
    'http://localhost:3000',
    'http://127.0.0.1:3000',
    'http://localhost:5173',
    'http://127.0.0.1:5173',
    'http://localhost:5500',
    'http://127.0.0.1:5500',
]
cors_origins = [
    origin.strip()
    for origin in os.getenv('CORS_ORIGINS', ','.join(default_cors_origins)).split(',')
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_methods=['*'],
    allow_headers=['Authorization', 'Content-Type'],
)
app.mount(
    '/static',
    StaticFiles(directory=os.path.join(os.path.dirname(__file__), 'static')),
    name='static',
)

Base.metadata.create_all(bind=engine)

USER_EMAIL = os.getenv('USER_EMAIL', 'absalon@gmail.com')
USER_PASSWORD = os.getenv('USER_PASSWORD', '123456789')



class User(BaseModel):
    email: str
    password: str


class BearerJWT(HTTPBearer):
    """Extrae el token del header 'Authorization: Bearer <token>' y lo valida."""

    async def __call__(self, request: Request):
        auth = await super().__call__(request)
        try:
            data = validateToken(auth.credentials)
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail='El token ha expirado')
        except jwt.PyJWTError:
            raise HTTPException(status_code=401, detail='Token inválido')
        if data.get('email') != USER_EMAIL:
            raise HTTPException(status_code=403, detail='Credenciales incorrectas')


# ---------- Modelos ----------
class Movie(BaseModel):
    id: Optional[int] = None
    titulo: str = Field(default='Titulo de la pelicula', min_length=3, max_length=60)
    descripcion: str = Field(default='Descripcion de la pelicula', min_length=15, max_length=100)
    año: int = Field(default=2023)
    rating: float = Field(ge=1, le=10)
    categoria: str = Field(default='Aqui va la categoria', min_length=3, max_length=30)


# ---------- Sesión de base de datos ----------
def get_db():
    """Entrega una sesión por petición y la cierra siempre al terminar."""
    db = Session()
    try:
        yield db
    finally:
        db.close()


def movie_to_dict(m: ModelMovie) -> dict:
    """Convierte un registro de la BD en un diccionario listo para JSON."""
    return {c.name: getattr(m, c.name) for c in m.__table__.columns}


# ---------- Rutas ----------
@app.get("/", tags=['inicio'])
def read_root():
    return FileResponse(os.path.join(os.path.dirname(__file__), 'static', 'index.html'))


@app.post('/login', tags=['authentication'])
def login(user: User):
    email_ok = hmac.compare_digest(user.email, USER_EMAIL)
    pass_ok = hmac.compare_digest(user.password, USER_PASSWORD)
    if email_ok and pass_ok:
        # Solo el email va en el token: nunca la contraseña
        token: str = createToken({'email': user.email})
        return JSONResponse(status_code=200, content=token)
    raise HTTPException(status_code=401, detail='Correo o contraseña incorrectos')


@app.get('/movies', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def get_movies(db=Depends(get_db)):
    data = db.query(ModelMovie).all()
    return JSONResponse(content=[movie_to_dict(m) for m in data])


@app.get('/movies/{id}', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def get_movie(id: int = Path(ge=1, le=100), db=Depends(get_db)):
    data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not data:
        return JSONResponse(status_code=404, content={'message': 'Recurso no encontrado'})
    return JSONResponse(content=movie_to_dict(data))


@app.get('/movies/', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def get_movies_by_category(category: str = Query(min_length=3, max_length=30), db=Depends(get_db)):
    data = db.query(ModelMovie).filter(
        func.lower(ModelMovie.categoria) == category.lower()
    ).all()
    return JSONResponse(content=[movie_to_dict(m) for m in data])


@app.post('/movies', tags=['Movies'], status_code=201, dependencies=[Depends(BearerJWT())])
def create_movie(movie: Movie, db=Depends(get_db)):
    try:
        # Excluimos el id: lo asigna la base de datos automáticamente
        new_movie = ModelMovie(**movie.model_dump(exclude={'id'}))
        db.add(new_movie)
        db.commit()
        db.refresh(new_movie)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail='No se pudo guardar la pelicula en la base de datos'
        ) from exc

    return JSONResponse(
        status_code=201,
        content={
            'message': 'Se ha cargado una nueva pelicula',
            'movie': movie_to_dict(new_movie)
        }
    )


@app.put('/movies/{id}', tags=['Movies'], status_code=200, dependencies=[Depends(BearerJWT())])
def update_movie(id: int, movie: Movie, db=Depends(get_db)):
    data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not data:
        return JSONResponse(status_code=404, content={'message': 'Recurso no encontrado'})
    for campo, valor in movie.model_dump(exclude={'id'}).items():
        setattr(data, campo, valor)
    db.commit()
    return JSONResponse(content={'message': 'Se ha modificado la pelicula'})


@app.delete('/movies/{id}', tags=['Movies'], status_code=200, dependencies=[Depends(BearerJWT())])
def delete_movie(id: int, db=Depends(get_db)):
    data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not data:
        return JSONResponse(status_code=404, content={'message': 'Recurso no encontrado'})
    db.delete(data)
    db.commit()
    return JSONResponse(content={'message': 'Se ha eliminado la pelicula'})