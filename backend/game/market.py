import math
import logging
from random import Random
from backend.game.config import MarketConfig


class Market:
    def __init__(self, market_config: MarketConfig, rng: Random):
        self.rng = rng
        self.total_number_stock: list[tuple[int, int]] = [(0, 0)]
        self.prices: list[tuple[float, float]] = [market_config.initialPrices]
        self.drift = market_config.drift
        self.volatility = market_config.volatility
        self.demand_parameter = market_config.demandparameter
        self.mean_reversion_parameter = market_config.meanreversionparameter
        self.correlation = market_config.correlation

    def update(self, players: list) -> None:
        N = max(len(players), 1)
        total1 = sum(p.number_stock1 for p in players)
        total2 = sum(p.number_stock2 for p in players)
        self.total_number_stock.append((total1, total2))

        w1 = self.rng.gauss(0.0, 1.0)
        w2 = self.correlation * w1 + math.sqrt(1 - self.correlation ** 2) * self.rng.gauss(0.0, 1.0)

        if len(self.total_number_stock) < 3:
            stock2day = self.total_number_stock[0]
            stock1day = self.total_number_stock[0]
        else:
            stock2day = self.total_number_stock[-3]
            stock1day = self.total_number_stock[-2]

        demand1_raw = (3 * self.total_number_stock[-1][0] - 2 * stock1day[0] - stock2day[0]) / N
        demand1 = demand1_raw if demand1_raw > 0 else self.demand_parameter[1] * demand1_raw

        if self.prices[-1][0] > 120:
            price1 = 95.0
        else:
            price1 = (
                self.prices[-1][0]
                + self.drift[0]
                + self.volatility[0] * w1
                + self.mean_reversion_parameter[0] * (self.prices[-1][0] - self.prices[0][0])
                + self.demand_parameter[0] * demand1
            )

        demand2_raw = (3 * self.total_number_stock[-1][1] - 2 * stock1day[1] - stock2day[1]) / N
        demand2 = demand2_raw if demand2_raw > 0 else self.demand_parameter[1] * demand2_raw

        if self.prices[-1][1] > 118:
            price2 = 96.0
        else:
            price2 = (
                self.prices[-1][1]
                + self.drift[1]
                + self.volatility[1] * w2
                + self.mean_reversion_parameter[1] * (self.prices[-1][1] - self.prices[0][1])
                + self.demand_parameter[1] * demand2
            )

        logging.debug(f"demand1={demand1:.2f} demand2={demand2:.2f} price1={price1:.1f} price2={price2:.1f}")
        self.prices.append((round(price1, 2), round(price2, 2)))
