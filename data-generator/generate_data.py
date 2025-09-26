import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta
import random
import os
import time
from sqlalchemy import create_engine, text
import psycopg2

# Configuración de conexión a PostgreSQL
DB_CONFIG = {
    'host': 'postgres',  # nombre del servicio en docker-compose
    'port': 5432,
    'database': os.getenv('POSTGRES_DB', 'superset'),
    'user': os.getenv('POSTGRES_USER', 'superset'),
    'password': os.getenv('POSTGRES_PASSWORD', 'superset')
}

fake = Faker(['es_ES', 'en_US', 'pt_BR'])

def wait_for_postgres():
    """Esperar a que PostgreSQL esté listo"""
    max_retries = 30
    for i in range(max_retries):
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            conn.close()
            print("✅ PostgreSQL está listo!")
            return True
        except psycopg2.OperationalError:
            print(f"⏳ Esperando PostgreSQL... ({i+1}/{max_retries})")
            time.sleep(2)
    
    raise Exception("❌ No se pudo conectar a PostgreSQL")

def create_connection():
    """Crear conexión SQLAlchemy"""
    connection_string = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    return create_engine(connection_string)

def create_tables(engine):
    """Crear las tablas necesarias"""
    
    sql_create_tables = """
    -- Eliminar tablas si existen (para regenerar datos)
    DROP TABLE IF EXISTS user_ratings CASCADE;
    DROP TABLE IF EXISTS watchlist CASCADE;
    DROP TABLE IF EXISTS views CASCADE;
    DROP TABLE IF EXISTS episodes CASCADE;
    DROP TABLE IF EXISTS content CASCADE;
    DROP TABLE IF EXISTS users CASCADE;

    -- Crear tablas
    CREATE TABLE users (
        user_id SERIAL PRIMARY KEY,
        username VARCHAR(50),
        email VARCHAR(100),
        country VARCHAR(50),
        city VARCHAR(50),
        age INTEGER,
        gender VARCHAR(10),
        subscription_type VARCHAR(20),
        registration_date DATE,
        last_login TIMESTAMP
    );

    CREATE TABLE content (
        content_id SERIAL PRIMARY KEY,
        title VARCHAR(200),
        content_type VARCHAR(20),
        genre VARCHAR(50),
        duration_minutes INTEGER,
        release_year INTEGER,
        rating DECIMAL(2,1),
        director VARCHAR(100),
        country_origin VARCHAR(50),
        language VARCHAR(30),
        is_original BOOLEAN
    );

    CREATE TABLE episodes (
        episode_id SERIAL PRIMARY KEY,
        content_id INTEGER REFERENCES content(content_id),
        season_number INTEGER,
        episode_number INTEGER,
        episode_title VARCHAR(200),
        duration_minutes INTEGER,
        air_date DATE
    );

    CREATE TABLE views (
        view_id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(user_id),
        content_id INTEGER REFERENCES content(content_id),
        episode_id INTEGER,
        start_time TIMESTAMP,
        end_time TIMESTAMP,
        watch_duration_minutes INTEGER,
        completion_percentage DECIMAL(5,2),
        device_type VARCHAR(20),
        quality VARCHAR(10)
    );

    CREATE TABLE user_ratings (
        rating_id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(user_id),
        content_id INTEGER REFERENCES content(content_id),
        rating INTEGER CHECK (rating >= 1 AND rating <= 5),
        review_text TEXT,
        rating_date TIMESTAMP
    );

    CREATE TABLE watchlist (
        watchlist_id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(user_id),
        content_id INTEGER REFERENCES content(content_id),
        added_date TIMESTAMP,
        watched BOOLEAN DEFAULT FALSE
    );
    """
    
    with engine.connect() as conn:
        conn.execute(text(sql_create_tables))
        conn.commit()
    
    print("✅ Tablas creadas exitosamente")

def generate_users(num_users=5000):
    """Generar datos de usuarios"""
    print(f"🔄 Generando {num_users} usuarios...")
    
    users = []
    countries = ['España', 'México', 'Argentina', 'Colombia', 'Chile', 'Perú', 'Brasil', 'Francia']
    subscription_types = ['free', 'premium', 'family']
    
    for i in range(num_users):
        country = random.choice(countries)
        users.append({
            'username': fake.user_name(),
            'email': fake.email(),
            'country': country,
            'city': fake.city(),
            'age': random.randint(16, 65),
            'gender': random.choice(['M', 'F', 'Other']),
            'subscription_type': random.choice(subscription_types),
            'registration_date': fake.date_between(start_date='-2y', end_date='today'),
            'last_login': fake.date_time_between(start_date='-30d', end_date='now')
        })
    
    return pd.DataFrame(users)

def generate_content(num_content=500):
    """Generar contenido"""
    print(f"🔄 Generando {num_content} contenidos...")
    
    content = []
    genres = ['Drama', 'Comedia', 'Acción', 'Thriller', 'Documentales', 
              'Sci-Fi', 'Romance', 'Horror', 'Anime', 'Infantil', 'Musical']
    content_types = ['movie', 'series', 'documentary', 'special']
    countries = ['USA', 'España', 'Reino Unido', 'Francia', 'Corea del Sur', 'Japón']
    languages = ['Español', 'Inglés', 'Francés', 'Coreano', 'Japonés']
    
    # Algunos títulos más realistas
    movie_titles = [
        "El Último Horizonte", "Sombras del Pasado", "Ciudad Perdida", 
        "Tiempo de Venganza", "Corazones Rotos", "El Secreto del Bosque",
        "Luces de Neón", "El Viajero", "Mundos Paralelos", "La Profecía"
    ]
    
    series_titles = [
        "Los Guardianes", "Casa de Secretos", "El Detective", "Amor Prohibido",
        "La Academia", "Misterios del Norte", "Familia Real", "El Código"
    ]
    
    for i in range(num_content):
        content_type = random.choice(content_types)
        
        if content_type == 'movie':
            title = random.choice(movie_titles) + f" {random.randint(1, 5)}"
            duration = random.randint(90, 180)
        elif content_type == 'series':
            title = random.choice(series_titles)
            duration = random.randint(45, 60)  # duración por episodio
        else:
            title = fake.catch_phrase()
            duration = random.randint(30, 120)
        
        content.append({
            'title': title,
            'content_type': content_type,
            'genre': random.choice(genres),
            'duration_minutes': duration,
            'release_year': random.randint(2018, 2024),
            'rating': round(random.uniform(6.0, 9.5), 1),
            'director': fake.name(),
            'country_origin': random.choice(countries),
            'language': random.choice(languages),
            'is_original': random.choice([True, False])
        })
    
    return pd.DataFrame(content)

def generate_views(users_df, content_df, num_views=100000):
    """Generar visualizaciones"""
    print(f"🔄 Generando {num_views} visualizaciones...")
    
    views = []
    devices = ['mobile', 'tv', 'desktop', 'tablet']
    qualities = ['480p', '720p', '1080p', '4K']
    
    user_ids = users_df.index + 1  # IDs de usuarios
    content_ids = content_df.index + 1  # IDs de contenido
    
    for i in range(num_views):
        user_id = random.choice(user_ids)
        content_id = random.choice(content_ids)
        
        # Obtener duración del contenido
        content_row = content_df.loc[content_df.index == content_id - 1]
        max_duration = content_row['duration_minutes'].iloc[0]
        
        # Simulación más realística
        watch_duration = random.randint(1, max_duration)
        completion = min((watch_duration / max_duration) * 100, 100)
        
        start_time = fake.date_time_between(start_date='-90d', end_date='now')
        end_time = start_time + timedelta(minutes=watch_duration)
        
        views.append({
            'user_id': user_id,
            'content_id': content_id,
            'start_time': start_time,
            'end_time': end_time,
            'watch_duration_minutes': watch_duration,
            'completion_percentage': round(completion, 2),
            'device_type': random.choice(devices),
            'quality': random.choice(qualities)
        })
    
    return pd.DataFrame(views)

def generate_ratings(users_df, content_df, num_ratings=10000):
    """Generar ratings de usuarios"""
    print(f"🔄 Generando {num_ratings} ratings...")
    
    ratings = []
    user_ids = users_df.index + 1
    content_ids = content_df.index + 1
    
    reviews = [
        "Excelente contenido, muy recomendado",
        "Me gustó mucho la historia",
        "Entretenido pero predecible",
        "No cumplió mis expectativas",
        "Obra maestra del cine moderno",
        "Perfecto para pasar el rato",
        "Los efectos visuales son increíbles"
    ]
    
    for i in range(num_ratings):
        user_id = random.choice(user_ids)
        content_id = random.choice(content_ids)
        rating = random.randint(1, 5)
        
        ratings.append({
            'user_id': user_id,
            'content_id': content_id,
            'rating': rating,
            'review_text': random.choice(reviews) if random.random() > 0.3 else None,
            'rating_date': fake.date_time_between(start_date='-1y', end_date='now')
        })
    
    return pd.DataFrame(ratings)

def generate_episodes(content_df):
    """Generar episodios para series"""
    print("🔄 Generando episodios para series...")
    
    episodes = []
    
    # Solo generar episodios para series (no películas)
    series_df = content_df[content_df['content_type'] == 'series']
    
    for _, series in series_df.iterrows():
        content_id = series.name + 1  # ID de la serie
        
        # Número aleatorio de temporadas (1-5)
        num_seasons = random.randint(1, 5)
        
        for season in range(1, num_seasons + 1):
            # Número aleatorio de episodios por temporada (6-20)
            episodes_per_season = random.randint(6, 20)
            
            for episode in range(1, episodes_per_season + 1):
                episode_title = f"Episodio {episode}: {fake.catch_phrase()}"
                duration = random.randint(20, 60)  # 20-60 minutos
                air_date = fake.date_between(start_date='-2y', end_date='now')
                
                episodes.append({
                    'content_id': content_id,
                    'season_number': season,
                    'episode_number': episode,
                    'episode_title': episode_title,
                    'duration_minutes': duration,
                    'air_date': air_date
                })
    
    return pd.DataFrame(episodes)

def generate_watchlist(users_df, content_df, num_entries=15000):
    """Generar lista de seguimiento de usuarios"""
    print(f"🔄 Generando {num_entries} entradas de watchlist...")
    
    watchlist = []
    user_ids = users_df.index + 1
    content_ids = content_df.index + 1
    
    for i in range(num_entries):
        user_id = random.choice(user_ids)
        content_id = random.choice(content_ids)
        added_date = fake.date_time_between(start_date='-6m', end_date='now')
        watched = random.choice([True, False])  # 50% probabilidad de haber visto
        
        watchlist.append({
            'user_id': user_id,
            'content_id': content_id,
            'added_date': added_date,
            'watched': watched
        })
    
    return pd.DataFrame(watchlist)

def main():
    print("🚀 Iniciando generación de datos para plataforma de streaming...")
    
    # Esperar a que PostgreSQL esté listo
    wait_for_postgres()
    
    # Crear conexión
    engine = create_connection()
    
    # Crear tablas
    create_tables(engine)
    
    # Generar datos
    users_df = generate_users(5000)
    content_df = generate_content(500)
    episodes_df = generate_episodes(content_df)
    views_df = generate_views(users_df, content_df, 100000)
    ratings_df = generate_ratings(users_df, content_df, 10000)
    watchlist_df = generate_watchlist(users_df, content_df, 15000)
    
    # Insertar datos en PostgreSQL
    print("💾 Insertando datos en PostgreSQL...")
    
    users_df.to_sql('users', engine, if_exists='append', index=False)
    print("✅ Usuarios insertados")
    
    content_df.to_sql('content', engine, if_exists='append', index=False)
    print("✅ Contenido insertado")
    
    episodes_df.to_sql('episodes', engine, if_exists='append', index=False)
    print("✅ Episodios insertados")
    
    views_df.to_sql('views', engine, if_exists='append', index=False)
    print("✅ Visualizaciones insertadas")
    
    ratings_df.to_sql('user_ratings', engine, if_exists='append', index=False)
    print("✅ Ratings insertados")
    
    watchlist_df.to_sql('watchlist', engine, if_exists='append', index=False)
    print("✅ Watchlist insertada")
    
    print("🎉 ¡Datos generados exitosamente!")
    print(f"📊 Resumen:")
    print(f"   - Usuarios: {len(users_df):,}")
    print(f"   - Contenido: {len(content_df):,}")
    print(f"   - Episodios: {len(episodes_df):,}")
    print(f"   - Visualizaciones: {len(views_df):,}")
    print(f"   - Ratings: {len(ratings_df):,}")
    print(f"   - Watchlist: {len(watchlist_df):,}")

if __name__ == "__main__":
    main()