# File: src/model/base.py (CREATE THIS FILE)
from sqlalchemy.ext.declarative import declarative_base
# This ensures all models are imported and relationships can be resolved
__all__ = ['Base', 'Squadra', 'Calciatore', 'Stagione', 'Quotazione', 'Statistica']

# File: your_database_script.py (UPDATED MAIN SCRIPT)
import pandas as pd
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from pathlib import Path

# Import ALL models and the shared Base
from src.model.Base import Base
from src.model.Calciatore import Calciatore
from src.model.Quotazione import Quotazione
from src.model.Squadra import Squadra
from src.model.Stagione import Stagione
from src.model.Statistica import Statistica


# Remove this line - don't create another Base!
# Base = declarative_base()  # ❌ DELETE THIS LINE

def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_database_and_populate():
    """
    Step-by-step procedure to create SQLite database and populate it
    """

    # STEP 1: Create SQLite engine with foreign key support
    print("STEP 1: Creating SQLite database engine...")
    base_path = Path(__file__).resolve().parents[2]
    db_path = base_path / "data/db/fantacalcio.db"
    engine = create_engine(f"sqlite:///{db_path}", echo=True)

    # Enable foreign key constraints
    event.listen(engine, "connect", enable_foreign_keys)

    # STEP 2: Create all tables
    print("\nSTEP 2: Creating database schema...")
    Base.metadata.create_all(engine)
    print("✓ All tables created successfully")

    # STEP 3: Create session
    print("\nSTEP 3: Creating database session...")
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        # STEP 4: Prepare your raw data
        print("\nSTEP 4: Loading raw data...")
        quotations_parquet_path = base_path / "data/dataframe/quotazioni.parquet"
        stats_parquet_path = base_path / "data/dataframe/stats.parquet"

        # Load DataFrames from parquet files
        df_quotations = pd.read_parquet(quotations_parquet_path)
        df_stats = pd.read_parquet(stats_parquet_path)

        print(f"✓ Loaded quotations data: {len(df_quotations)} records")
        print(f"✓ Loaded statistics data: {len(df_stats)} records")

        # Convert DataFrames to list of dictionaries
        raw_quotations_data = df_quotations.to_dict('records')
        raw_stats_data = df_stats.to_dict('records')

        # STEP 5: Populate Squadra table
        print("\nSTEP 5: Populating Squadra table...")
        squadre_names = set()

        # Collect unique team names from both datasets
        for row in raw_quotations_data:
            squadre_names.add(row["Squadra"])
        for row in raw_stats_data:
            squadre_names.add(row["Squadra"])

        squadre_dict = {}
        for nome_squadra in squadre_names:
            squadra = Squadra(Nome=nome_squadra)
            session.add(squadra)
            session.flush()
            squadre_dict[nome_squadra] = squadra.Id
            print(f"  ✓ Added squadra: {nome_squadra} (ID: {squadra.Id})")

        session.commit()

        # STEP 6: Populate Calciatore table
        print("\nSTEP 6: Populating Calciatore table...")
        calciatori_dict = {}

        # From quotations data
        for row in raw_quotations_data:
            if row["Id"] not in calciatori_dict:
                calciatore = Calciatore(
                    Id=row["Id"],
                    Nome=row["Nome"],
                    AnnoNascita=None
                )
                session.add(calciatore)
                calciatori_dict[row["Id"]] = calciatore
                print(f"  ✓ Added calciatore: {row['Nome']} (ID: {row['Id']})")

        # From statistics data
        for row in raw_stats_data:
            if row["Id"] not in calciatori_dict:
                calciatore = Calciatore(
                    Id=row["Id"],
                    Nome=row["Nome"],
                    AnnoNascita=None
                )
                session.add(calciatore)
                calciatori_dict[row["Id"]] = calciatore
                print(f"  ✓ Added calciatore: {row['Nome']} (ID: {row['Id']})")

        session.commit()

        # STEP 7: Populate Stagione table
        print("\nSTEP 7: Populating Stagione table...")
        stagioni = set(row["Stagione"] for row in raw_stats_data)

        for stagione_name in stagioni:
            stagione = Stagione(IdStagione=stagione_name)
            session.add(stagione)
            print(f"  ✓ Added stagione: {stagione_name}")

        session.commit()

        # STEP 8: Populate Quotazione table
        print("\nSTEP 8: Populating Quotazione table...")

        for row in raw_quotations_data:
            quotazione = Quotazione(
                IdCalciatore=row["Id"],
                IdSquadra=squadre_dict[row["Squadra"]],
                Ruolo=row["R"],
                CostoIniziale=row.get("Qt.I"),
                CostoAttuale=row.get("Qt.A")
            )
            session.add(quotazione)

        session.commit()
        print(f"✓ Added {len(raw_quotations_data)} quotazioni")

        # STEP 9: Populate Statistica table
        print("\nSTEP 9: Populating Statistica table...")

        for row in raw_stats_data:
            statistica = Statistica(
                IdCalciatore=row["Id"],
                IdStagione=row["Stagione"],
                R=row["R"],
                Rm=row["Rm"],
                Nome=row["Nome"],
                Squadra=row["Squadra"],
                Pv=row["Pv"],
                Mv=row["Mv"],
                Fm=row["Fm"],
                Gf=row["Gf"],
                Gs=row["Gs"],
                Rp=row["Rp"],
                Rc=row["Rc"],
                R_plus=row["R+"],
                R_minus=row["R-"],
                Ass=row["Ass"],
                Amm=row["Amm"],
                Esp=row["Esp"],
                Au=row["Au"]
            )
            session.add(statistica)

        session.commit()
        print(f"✓ Added {len(raw_stats_data)} statistiche")

        # STEP 10: Verify the data
        print("\nSTEP 10: Verifying database population...")
        print(f"Total Calciatori: {session.query(Calciatore).count()}")
        print(f"Total Squadre: {session.query(Squadra).count()}")
        print(f"Total Quotazioni: {session.query(Quotazione).count()}")
        print(f"Total Stagioni: {session.query(Stagione).count()}")
        print(f"Total Statistiche: {session.query(Statistica).count()}")

        print("\n✓ Database creation and population completed successfully!")

    except Exception as e:
        print(f"Error during database operations: {e}")
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    create_database_and_populate()