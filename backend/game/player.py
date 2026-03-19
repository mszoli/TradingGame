class Player:
    def __init__(self, username: str):
        self.username = username
        self.number_stock1: int = 0
        self.number_stock2: int = 0
        self.current_value: float = 0.0
        self.actual_money: float = 0.0

    def update1(self, action: int, prices: tuple[float, float]) -> None:
        if action == 1:
            self.number_stock1 += 1
            self.actual_money -= prices[0]
        elif action == 2:
            self.number_stock2 += 1
            self.actual_money -= prices[1]
        elif action == -1:
            self.actual_money += prices[0] * self.number_stock1
            self.number_stock1 = 0
        elif action == -2:
            self.actual_money += prices[1] * self.number_stock2
            self.number_stock2 = 0
        # action == 0: pass

    def update2(self, prices: tuple[float, float]) -> None:
        self.current_value = (
            self.actual_money
            + self.number_stock1 * prices[0]
            + self.number_stock2 * prices[1]
        )
