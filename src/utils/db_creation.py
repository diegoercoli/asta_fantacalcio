import pandas as pd
from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
import sqlite3

from src.model import Stagione
from src.model.Calciatore import Calciatore
from src.model.Quotazione import Quotazione
from src.model.Squdra import Squadra
from src.model.Statistica import Statistica

Base = declarative_base()
# Enable foreign key constraints in SQLite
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
    engine = create_engine('sqlite:///fantacalcio.db', echo=True)

    # Enable foreign key constraints
    from sqlalchemy import event
    event.listen(engine, "connect", enable_foreign_keys)

    # STEP 2: Create all tables
    print("\nSTEP 2: Creating database schema...")
    Base.metadata.create_all(engine)
    print("✓ All tables created successfully")

    # STEP 3: Create session
    print("\nSTEP 3: Creating database session...")
    Session = sessionmaker(bind=engine)
    session = Session()

    # STEP 4: Prepare your raw data (replace with actual data loading)
    print("\nSTEP 4: Loading raw data...")
    quotations_parquet_path = "../../data/raw/quotations.parquet"
    stats_parquet_path = "../../data/raw/stats.parquet"
    try:
        # Load DataFrames from parquet files
        df_quotations = pd.read_parquet(quotations_parquet_path)
        df_stats = pd.read_parquet(stats_parquet_path)

        print(f"✓ Loaded quotations data: {len(df_quotations)} records")
        print(f"✓ Loaded statistics data: {len(df_stats)} records")

        # Convert DataFrames to list of dictionaries
        raw_quotations_data = df_quotations.to_dict('records')
        raw_stats_data = df_stats.to_dict('records')

        print(f"✓ Converted quotations to records format")
        print(f"✓ Converted statistics to records format")

    except FileNotFoundError as e:
        print(f"Error: Could not find parquet file - {e}")
        print(f"Please ensure '{quotations_parquet_path}' and '{stats_parquet_path}' are accessible")
        return
    except Exception as e:
        print(f"Error loading parquet files: {e}")
        return

    # STEP 5: Populate Squadra table
    print("\nSTEP 5: Populating Squadra table...")
    squadre_names = set()

    # Collect unique team names from both datasets
    for row in raw_quotations_data:
        squadre_names.add(row["Squadra"])
    for row in raw_stats_data:
        squadre_names.add(row["Squadra"])

    squadre_dict = {}  # To map team names to IDs
    for nome_squadra in squadre_names:
        squadra = Squadra(Nome=nome_squadra)
        session.add(squadra)
        session.flush()  # Get the ID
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
                AnnoNascita=None  # Not available in current data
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
        print(f"  ✓ Added quotazione for {row['Nome']} at {row['Squadra']}")

    session.commit()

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
        print(f"  ✓ Added statistica for {row['Nome']} in {row['Stagione']}")

    session.commit()

    # STEP 10: Verify the data
    print("\nSTEP 10: Verifying database population...")

    print(f"Total Calciatori: {session.query(Calciatore).count()}")
    print(f"Total Squadre: {session.query(Squadra).count()}")
    print(f"Total Quotazioni: {session.query(Quotazione).count()}")
    print(f"Total Stagioni: {session.query(Stagione).count()}")
    print(f"Total Statistiche: {session.query(Statistica).count()}")

    # Sample query to verify relationships
    print("\nSample data verification:")
    for stat in session.query(Statistica).limit(3):
        print(f"  {stat.Nome} ({stat.calciatore.Nome}) played for {stat.Squadra} in {stat.stagione.IdStagione}")

    session.close()
    print("\n✓ Database creation and population completed successfully!")


# Function to load data from your actual DataFrames
def load_data_from_dataframes(df_quotations, df_stats):
    """
    Alternative function to load data from your actual pandas DataFrames
    """

    # Convert DataFrames to list of dictionaries
    raw_quotations_data = df_quotations.to_dict('records')
    raw_stats_data = df_stats.to_dict('records')

    # Follow the same steps as above but use the actual data
    # ... (rest of the implementation would be similar)

    return raw_quotations_data, raw_stats_data


if __name__ == "__main__":
    create_database_and_populate()
