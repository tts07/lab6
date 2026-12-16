"""Сортировка множества id по полю записи и направлению."""
import bisect

KEYS = {"id", "date", "product", "volume", "destination", "transport", "status"}

def sort_ids(reg, ids, key="date", reverse=False):
    if key not in KEYS:
        raise ValueError(f"неизвестный ключ сортировки: {key!r}")
    return sorted(ids, key=lambda sid: reg.records[sid][key], reverse=reverse)

def sort_by_keys(reg, ids, *keys, reverse=False):
    """Сортировка по нескольким полям: ключ – кортеж значений.
    ЧАСТЬ 2: тай-брейк по id даёт детерминированный порядок при равных ключах."""
    for k in keys:
        if k not in KEYS:
            raise ValueError(f"неизвестный ключ сортировки: {k!r}")
    return sorted(ids,
                  key=lambda sid: tuple(reg.records[sid][k] for k in keys)
                  + (sid,),      # тай-брейк по id
                  reverse=reverse)

# --- ЧАСТЬ 2: бинарный поиск по отсортированному списку id ---
def binary_search(reg, ids_sorted, key, value):
    """bisect по отсортированному списку id.
    ids_sorted должен быть результатом sort_ids(reg, ..., key=key).
    Возвращает id или None."""
    if key not in KEYS:
        raise ValueError(f"неизвестный ключ сортировки: {key!r}")
    values = [reg.records[sid][key] for sid in ids_sorted]
    pos = bisect.bisect_left(values, value)
    if pos < len(values) and values[pos] == value:
        return ids_sorted[pos]
    return None