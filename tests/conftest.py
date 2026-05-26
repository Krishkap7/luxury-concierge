import os
# Force stub mode + isolated SQLite BEFORE importing concierge.
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from concierge.db import Base
from concierge import models  # noqa: F401 register tables
from concierge import tools   # noqa: F401 register tools


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def member(db):
    from concierge.models import Member
    m = Member(
        name="Alex Rivera",
        email="alex@example.com",
        phone="+15551234567",
        tier="premier",
        preferences={},
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@pytest.fixture
def vendor(db):
    from concierge.models import Vendor
    v = Vendor(name="Carbone", category="restaurant", location="NYC", notes={"log": []})
    db.add(v)
    db.commit()
    db.refresh(v)
    return v
