# pytest-версия автотестов. Запуск: pytest test_dispatch_pytest.py -v
import json
import os
import pytest

from models import make_shipment, add_reference, PRODUCTS
from storage import Registry
from search import multi, by_product, by_status, by_destination
from sorting import sort_by_keys, binary_search
from report import summary, export_summary

TEST_JSON = "shipments_pytest.json"

DEMO = [
    ("2026-10-05", "АИ-92",       2400, "НПЗ Омск",        "жд",   "доставлено"),
    ("2026-11-02", "ДТ",          5100, "Станция Войновка", "жд",   "в пути"),
    ("2026-11-18", "АИ-95",       1800, "НПЗ Омск",        "авто", "погрузка"),
    ("2026-11-20", "мазут М-100", 7300, "Порт Приморск",   "вода", "план"),
    ("2026-11-25", "СУГ",          900, "ГНС Челябинск",   "авто", "план"),
]

@pytest.fixture
def reg(tmp_path):
    path = tmp_path / TEST_JSON
    r = Registry(str(path))
    for date, product, volume, dest, transport, status in DEMO:
        r.add(make_shipment(r.next_id(), date, product, volume,
                            dest, transport, status))
    return r

def test_multi_empty(reg):
    ids = multi(reg)
    assert ids == set()
    assert isinstance(ids, set)

def test_multi_one_criterion(reg):
    ids = multi(reg, status="в пути")
    assert ids == by_status(reg, "в пути") == {2}
    assert multi(reg, status="в пути", date_from=None, date_to=None) == ids

def test_copy_not_link(reg):
    ids = by_product(reg, "АИ-92")
    ids.add(999)
    assert 999 not in reg.by_product["АИ-92"]
    assert reg.by_product["АИ-92"] == {1}

def test_add_reference_twice(reg):
    assert add_reference("products", "Керосин ТС-1") is True
    assert "Керосин ТС-1" in PRODUCTS
    assert add_reference("products", "Керосин ТС-1") is False
    with pytest.raises(KeyError):
        add_reference("no_such", "x")

def test_shipment_after_refill(reg):
    rec = make_shipment(reg.next_id(), "2026-11-30", "Керосин ТС-1", 1200,
                        "НПЗ Омск", "жд", "план")
    assert rec["product"] == "Керосин ТС-1"
    with pytest.raises(ValueError):
        make_shipment(99, "2026-11-30", "Керосин ТС-2", 100,
                      "НПЗ Омск", "жд", "план")
    reg.add(rec)

def test_destination_substring(reg):
    assert by_destination(reg, "Омск") == {1, 3}
    assert by_destination(reg, "Войновка") == {2}
    assert by_destination(reg, "zzz") == set()

def test_volume_bounds(reg):
    with pytest.raises(ValueError):
        make_shipment(99, "2026-11-30", "АИ-92", 0, "НПЗ Омск", "жд", "план")
    with pytest.raises(ValueError):
        make_shipment(99, "2026-11-30", "АИ-92", 100001, "НПЗ Омск", "жд", "план")

def test_summary_full(reg):
    ids = reg.all_ids()
    s = summary(reg, ids)
    assert sum(s["volume_by_product"].values()) == \
           sum(s["volume_by_status"].values()) == 17500
    assert s["unique_destinations"] == 4

def test_export_summary(reg, tmp_path):
    path = tmp_path / "summary_test.json"
    ids = reg.all_ids()
    assert export_summary(reg, ids, str(path)) is True
    with open(path, encoding="utf-8") as fh:
        assert json.load(fh) == summary(reg, ids)
    empty = Registry(str(tmp_path / "shipments_empty.json"))
    assert export_summary(empty, set(), str(tmp_path / "summary_empty.json")) is False
    assert not (tmp_path / "summary_empty.json").exists()

def test_persistence(reg, tmp_path):
    path = str(tmp_path / "persist.json")
    r1 = Registry(path)
    for date, product, volume, dest, transport, status in DEMO:
        r1.add(make_shipment(r1.next_id(), date, product, volume,
                             dest, transport, status))
    r2 = Registry(path)
    assert r2.records == r1.records
    assert r2.by_product["АИ-92"] == {1}

def test_delete_last_id(reg):
    reg.add(make_shipment(reg.next_id(), "2026-11-30", "Керосин ТС-1", 1200,
                          "НПЗ Омск", "жд", "план"))
    assert reg.delete(6) is True
    assert "Керосин ТС-1" not in reg.by_product

def test_edit_and_remove_ref(reg):
    assert reg.edit(5, status="погрузка") is True
    assert 5 not in reg.by_status.get("план", set())
    assert 5 in reg.by_status["погрузка"]
    assert summary(reg, reg.all_ids())["volume_by_status"]["погрузка"] == 2700

    ok, reason = reg.remove_reference("statuses", "доставлено")
    assert ok is False and "by_status" in reason

    assert add_reference("products", "Тест-маркер") is True
    ok, reason = reg.remove_reference("products", "Тест-маркер")
    assert ok is True and "Тест-маркер" not in PRODUCTS

    ids_sorted = sort_by_keys(reg, reg.all_ids(), "date")
    assert binary_search(reg, ids_sorted, "date", "2026-11-20") == 4
    assert binary_search(reg, ids_sorted, "date", "2026-12-31") is None