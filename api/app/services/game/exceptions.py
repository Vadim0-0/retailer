class GameError(Exception):
  """Base game service exception."""


class GameNotFoundError(GameError):
  def __init__(self, game_id: int):
    self.game_id = game_id

    super().__init__(f"Игра с ID {game_id} не найдена")


class GameInactiveError(GameError):
  def __init__(self, game_id: int):
    self.game_id = game_id

    super().__init__(f"Игра с ID {game_id} находится в архиве")


class EmptyKioskCatalogError(GameError):
  def __init__(self):
    super().__init__("В каталоге отсутствуют активные товары для ларька")
