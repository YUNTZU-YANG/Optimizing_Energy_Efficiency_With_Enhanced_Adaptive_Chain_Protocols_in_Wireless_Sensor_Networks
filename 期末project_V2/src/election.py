from src.init import *
import random

def zeros(row, column=1):
    return [[0] * column for _ in range(row)] if row > 1 else [0] * column

def start(sensors: list[Sensor], my_model, round_number: int, state: int, protocol: str):
    CH = []
    for sensor in sensors[:-1]:
        if sensor.E > 0 and sensor.G <= 0:
            a = sensor.E / sensor.Eo
            b = round(sensor.rs / (1 / my_model.p))
            c = a + b * (1 - a)
            temp_rand = random.uniform(0, 1)
            if protocol == 'O3E':
                sector_factor = 1.0 if sensor.sector == 'left' else 0.8
            else:
                sector_factor = 1.0
            if state == 1:
                value = (my_model.p / (1 - my_model.p * (round_number % (1 / my_model.p)))) * c * sector_factor
            elif state == 2:
                value = (my_model.p / (1 - my_model.p * (round_number % (1 / my_model.p)))) * a * sector_factor
            else:
                value = (my_model.p / (1 - my_model.p * (round_number % (1 / my_model.p)))) * sector_factor
            if temp_rand <= value:
                CH.append(sensor.id)
                sensor.type = 'C'
                sensor.rs = 0
                sensor.G = round(1 / my_model.p) - 1
            else:
                sensor.rs += 1
    return CH