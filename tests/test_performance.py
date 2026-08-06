import time, sys, os, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from parser import parse, tokenize
from SQLEngine import execute
from utils import _TO_NUMBER_CACHE

QUERY = "SELECT stack, AVG(salary) FROM data/big_users.csv WHERE age > 25 GROUP BY stack ORDER BY AVG(salary) DESC"
ITERATIONS = 50

def measure_time():
    start = time.perf_counter()
    for _ in range(ITERATIONS):
        execute(parse(tokenize(QUERY)))
    end = time.perf_counter()
    return (end - start) / ITERATIONS

DATA_FILE = 'data/big_users.csv'

@pytest.mark.skipif(not os.path.exists(DATA_FILE), reason="Файл с большими данными не найден")
def test_cache_speedup():
    # Прогрев
    execute(parse(tokenize(QUERY)))

    # С кешем
    cached_time = measure_time()

    # Без кеша 
    cache_backup = _TO_NUMBER_CACHE.copy()
    _TO_NUMBER_CACHE.clear()
    no_cache_time = measure_time()
    _TO_NUMBER_CACHE.update(cache_backup)

    print(f"С кешем:    {cached_time:.6f} сек")
    print(f"Без кеша:   {no_cache_time:.6f} сек")
    if no_cache_time > 0:
        print(f"Ускорение:  {no_cache_time / cached_time:.2f}x")

    assert cached_time < no_cache_time, "Кеш должен ускорять вычисления"