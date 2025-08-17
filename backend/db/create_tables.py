from .models import Base
from .session import engine

def create_tables():
    print("📦 Creating tables...")
    Base.metadata.drop_all(bind=engine)   # clears old tables
    Base.metadata.create_all(bind=engine) # creates fresh ones
    print("✅ Tables created successfully.")

if __name__ == "__main__":
    create_tables()
