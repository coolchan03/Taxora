import pytest

from taxora.clients import (
    Client,
    ClientDirectory,
    ClientError,
    EntityType,
    Tin,
    TinKind,
    is_client_id,
    new_client_id,
    normalize_client_code,
)

# All TINs below are synthetic and structurally valid only.
SYN_SSN = "123-45-6789"
SYN_EIN = "12-3456789"


def test_ulid_sortable_and_valid():
    a = new_client_id(now_ms=1_000, randomness=b"\xff" * 10)
    b = new_client_id(now_ms=1_001, randomness=b"\x00" * 10)
    assert is_client_id(a) and is_client_id(b)
    assert a < b
    assert len(a) == 26
    assert not is_client_id("not-a-ulid")


def test_client_code_rules():
    assert normalize_client_code(" smith001 ") == "SMITH001"
    for bad in ["", "-ABC", "A" * 21, "has space"]:
        with pytest.raises(ClientError):
            normalize_client_code(bad)


def test_tin_validation_and_masking():
    ssn = Tin(TinKind.SSN, SYN_SSN)
    assert ssn.formatted() == "123-45-6789"
    assert ssn.masked() == "XXX-XX-6789"
    assert "123-45" not in str(ssn) and "123-45" not in repr(ssn)
    assert Tin("ein", SYN_EIN).formatted() == "12-3456789"
    assert Tin("itin", "912-70-1234").masked() == "XXX-XX-1234"
    for kind, bad in [("ssn", "000-12-3456"), ("ssn", "666-12-3456"), ("ssn", "900-12-3456"),
                      ("ssn", "123-00-4567"), ("ssn", "123-45-0000"), ("ssn", "12345678"),
                      ("itin", "912-40-1234"), ("itin", "812-70-1234"), ("ein", "00-1234567")]:
        with pytest.raises(ClientError):
            Tin(kind, bad)


def test_entity_tin_compatibility():
    Client(new_client_id(), "IND1", "Sample Person", EntityType.INDIVIDUAL, Tin("ssn", SYN_SSN))
    Client(new_client_id(), "BIZ1", "Sample LLC", EntityType.PARTNERSHIP, Tin("ein", SYN_EIN))
    with pytest.raises(ClientError):
        Client(new_client_id(), "BIZ2", "Sample Inc", EntityType.C_CORPORATION, Tin("ssn", SYN_SSN))
    with pytest.raises(ClientError):
        Client(new_client_id(), "IND2", "Sample", EntityType.INDIVIDUAL, Tin("ein", SYN_EIN))


def test_return_types():
    c = Client(new_client_id(), "S1", "Sample S Corp", "s_corporation")
    assert c.return_types == ("1120-S",)


def test_directory_unique_codes_and_rename_history():
    d = ClientDirectory()
    a = d.create("b002", "Beta Co", EntityType.C_CORPORATION)
    d.create("a001", "Alpha Co", EntityType.PARTNERSHIP)
    with pytest.raises(ClientError):
        d.create("A001", "Dup", EntityType.PARTNERSHIP)
    assert [c.client_code for c in d.sorted()] == ["A001", "B002"]
    original_id = a.client_id
    d.rename_code(original_id, "c003")
    assert d.by_code("C003").client_id == original_id
    assert a.code_history == ["B002"]
    with pytest.raises(KeyError):
        d.by_code("B002")
    with pytest.raises(ClientError):
        d.rename_code(original_id, "A001")
    assert [c.name for c in d.sorted("name")] == ["Alpha Co", "Beta Co"]
