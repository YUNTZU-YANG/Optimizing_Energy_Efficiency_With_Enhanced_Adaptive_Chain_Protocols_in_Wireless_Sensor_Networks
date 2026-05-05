import numpy as np
import sys
import importlib.util

spec = importlib.util.spec_from_file_location('module.name', '19_Optimizing_Energy_Efficiency_With_Enhanced_Adaptive_Chain_Protocols_in_Wireless_Sensor_Networks_Compare.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

def get_metrics(alive_history, num_nodes):
    fnd = -1; hnd = -1; lnd = len(alive_history) - 1
    for r, alive in enumerate(alive_history):
        if alive < num_nodes and fnd == -1: fnd = r
        if alive <= num_nodes / 2 and hnd == -1: hnd = r
        if alive == 0: lnd = r; break
    return fnd, hnd, lnd

scenarios = [
    {'name': 'Standard (100 nodes, 100x100, sink at 50,200)', 'n': 100, 'field': (100, 100), 'sink': (50, 200)},
    {'name': 'Dense (200 nodes, 100x100, sink at 50,200)', 'n': 200, 'field': (100, 100), 'sink': (50, 200)},
    {'name': 'Large (100 nodes, 200x200, sink at 100,300)', 'n': 100, 'field': (200, 200), 'sink': (100, 300)},
    {'name': 'Sink Center (100 nodes, 100x100, sink at 50,50)', 'n': 100, 'field': (100, 100), 'sink': (50, 50)},
    {'name': 'Sink Far (100 nodes, 100x100, sink at 50,500)', 'n': 100, 'field': (100, 100), 'sink': (50, 500)},
]

for sc in scenarios:
    n_name = sc['name']
    print(f'\n--- Scenario: {n_name} ---')
    np.random.seed(42)
    _, h1 = p.simulate_o3eacp(num_nodes=sc['n'], field_size=sc['field'], sink=sc['sink'], max_rounds=3000)
    m1 = get_metrics(h1, sc['n'])
    print(f'O3EACP      : FND={m1[0]}, HND={m1[1]}, LND={m1[2]}')

    np.random.seed(42)
    _, h2 = p.simulate_o3eacp_advanced(num_nodes=sc['n'], field_size=sc['field'], sink=sc['sink'], max_rounds=3000)
    m2 = get_metrics(h2, sc['n'])
    print(f'O3EACP-ADV1 : FND={m2[0]}, HND={m2[1]}, LND={m2[2]}')
    
    np.random.seed(42)
    _, h3 = p.simulate_o3eacp_advance2(num_nodes=sc['n'], field_size=sc['field'], sink=sc['sink'], max_rounds=3000)
    m3 = get_metrics(h3, sc['n'])
    print(f'O3EACP-ADV2 : FND={m3[0]}, HND={m3[1]}, LND={m3[2]}')

    def calc_percent(new, old):
        if old == 0 or old == -1: return 0.0
        return ((new - old) / old) * 100

    print("\n百分比提升比較 (相較於 O3EACP):")
    print(f"ADV1 提升 -> FND: {calc_percent(m2[0], m1[0]):.2f}%, HND: {calc_percent(m2[1], m1[1]):.2f}%, LND: {calc_percent(m2[2], m1[2]):.2f}%")
    print(f"ADV2 提升 -> FND: {calc_percent(m3[0], m1[0]):.2f}%, HND: {calc_percent(m3[1], m1[1]):.2f}%, LND: {calc_percent(m3[2], m1[2]):.2f}%")
