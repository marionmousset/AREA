from sqlalchemy import (
    JSON,
    ForeignKey,
    String,
    UniqueConstraint,
    create_engine,
    func,
    select,
    text,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

engine = create_engine("mysql+pymysql://root:spike@localhost:3306/spike")

with engine.connect() as connection:
    version = connection.execute(text("SELECT VERSION()")).scalar()
    print("Version MySql : ", version)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))

class Workflow(Base):
    __tablename__ = "workflows"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(100))
    definition: Mapped[dict] = mapped_column(JSON)
    owner: Mapped[User] = relationship()

class Run(Base):
    __tablename__ = "runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    workflow_id: Mapped[int] = mapped_column(ForeignKey("workflows.id"))
    status: Mapped[str] = mapped_column(String(20))
    workflow: Mapped[Workflow] = relationship()

class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(primary_key=True)
    hook_id: Mapped[int]
    external_event_id: Mapped[str] = mapped_column(String(255))
    __table_args__ = (UniqueConstraint("hook_id", "external_event_id"),)

Base.metadata.drop_all(engine)
Base.metadata.create_all(engine)
print("Tables créées :", list(Base.metadata.tables))

with Session(engine) as session:
    alice = User(name="alice")

    wf_a = Workflow(
        name="Workflow A",
        owner=alice,
        definition={"nodes": [
            {"id": "trigger", "type": "new_mail"},
            {"id": "node_1", "type": "send_mail"},
        ]},
    )
    wf_b = Workflow(
        name="Workflow B",
        owner=alice,
        definition={"nodes": [
            {"id": "trigger", "type": "new_file"},
            {"id": "node_1", "type": "post_message"},
        ]},
    )

    run = Run(workflow=wf_a, status="success")

    session.add_all([alice, wf_a, wf_b, run])
    session.commit()

    print("Données insérées :",
          session.query(User).count(), "user,",
          session.query(Workflow).count(), "workflows,",
          session.query(Run).count(), "run")

with Session(engine) as session:
    requete = select(Workflow).where(
        func.json_contains(
            Workflow.definition,
            '{"type": "send_mail"}',
            "$.nodes",
        ) == 1
    )
    for wf in session.scalars(requete):
        print("Trouvé :", wf.name, "- propriétaire :", wf.owner.name)

def inserer_evenement(event_id):
    with Session(engine) as session:
        try:
            session.add(Event(hook_id=1, external_event_id=event_id))
            session.commit()
            print(f"'{event_id}' inséré")
        except IntegrityError:
            session.rollback()
            print(f"'{event_id}' refusé par la base (doublon)")

inserer_evenement("abc2")
inserer_evenement("abc2")
inserer_evenement("ABC2")

with Session(engine) as session:
    print("Nombre d'événements :", session.query(Event).count())