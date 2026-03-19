class MarketConfig:
    def __init__(self):
        self.initialPrices = (100, 100)
        self.drift = (0.3, 0.3)
        self.volatility = (1.5, 1.5)
        self.demandparameter = (0.3, 2.5)
        self.meanreversionparameter = (0, 0)
        self.correlation = 0.5
