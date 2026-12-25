from ..game import GameError


class DayConflictError(GameError):
  def __init__(
    self,
    current_day: int,
    detail: str,
  ):
    self.current_day = current_day

    super().__init__(detail)
