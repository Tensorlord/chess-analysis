"""The arrows and marked squares drawn with the right mouse button on the board of a
reviewed game, as on chess.com, in Chromium against the served application.
"""

import pytest
from playwright import sync_api
from test_game_board_clocks_page import (  # noqa: F401  (the fixtures)
    WHITE_USER,
    address,
    browser,
    page,
    play_on_board,
    review,
    serve,
)

BOARD = "[data-game-review] .board"


@pytest.fixture
def board(address, page):  # noqa: F811
    """The page with the board of a game at its start position."""
    review(page, address, WHITE_USER)
    sync_api.expect(page.locator(f"{BOARD} [data-piece=wp][data-square=e2]")).to_have_count(1)
    return page


def centre(page: sync_api.Page, name: str) -> tuple[float, float]:
    box = page.locator(f"{BOARD} rect[data-square={name}]").bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def right_drag(page: sync_api.Page, source: str, target: str, key: str | None = None):
    if key is not None:
        page.keyboard.down(key)
    page.mouse.move(*centre(page, source))
    page.mouse.down(button="right")
    page.mouse.move(*centre(page, target), steps=5)
    page.mouse.up(button="right")
    if key is not None:
        page.keyboard.up(key)


def arrows(page: sync_api.Page) -> sync_api.Locator:
    return page.locator(f"{BOARD} g.arrows > g")


def marked(page: sync_api.Page) -> sync_api.Locator:
    return page.locator(f"{BOARD} .marker[class*=marker-annotation-]")


def paint(locator: sync_api.Locator, property_name: str) -> str:
    return locator.evaluate(
        "(element, name) => getComputedStyle(element)[name]", property_name
    )


# The colours of chess.com for each key held with the right button: of the arrow, and of
# the marked square.
KEYS = [
    (None, "rgb(255, 170, 0)", "rgb(248, 85, 63)"),
    ("Shift", "rgb(159, 207, 63)", "rgb(159, 207, 63)"),
    ("Control", "rgb(248, 85, 63)", "rgb(255, 170, 0)"),
    ("Alt", "rgb(72, 193, 249)", "rgb(72, 193, 249)"),
]


@pytest.mark.parametrize(("key", "arrow_colour", "square_colour"), KEYS)
def test_the_right_button_draws_in_the_colour_of_the_key(
    board, key, arrow_colour, square_colour
):
    right_drag(board, "e2", "e4", key)
    right_drag(board, "d5", "d5", key)

    sync_api.expect(arrows(board)).to_have_count(1)
    assert paint(arrows(board).locator(".arrow-line"), "stroke") == arrow_colour
    sync_api.expect(marked(board)).to_have_count(1)
    assert paint(marked(board), "fill") == square_colour


def test_drawing_the_same_again_removes_it(board):
    for _ in range(2):
        right_drag(board, "e2", "e4")
        right_drag(board, "d5", "d5")

    sync_api.expect(arrows(board)).to_have_count(0)
    sync_api.expect(marked(board)).to_have_count(0)


def test_an_arrow_neither_moves_the_piece_nor_blocks_it(board):
    right_drag(board, "e2", "e4")
    sync_api.expect(board.locator(f"{BOARD} [data-piece=wp][data-square=e2]")).to_have_count(1)

    # Dragged from under the arrow.
    play_on_board(board, "e2", "e4")

    sync_api.expect(board.locator(f"{BOARD} [data-piece=wp][data-square=e4]")).to_have_count(1)


def test_a_left_click_removes_everything_drawn(board):
    right_drag(board, "e2", "e4")
    right_drag(board, "d5", "d5")
    sync_api.expect(arrows(board)).to_have_count(1)

    board.mouse.click(*centre(board, "a4"))

    sync_api.expect(arrows(board)).to_have_count(0)
    sync_api.expect(marked(board)).to_have_count(0)


def test_another_position_has_nothing_drawn(board):
    right_drag(board, "g1", "f3")
    right_drag(board, "d5", "d5")
    sync_api.expect(arrows(board)).to_have_count(1)

    board.keyboard.press("ArrowRight")

    sync_api.expect(arrows(board)).to_have_count(0)
    sync_api.expect(marked(board)).to_have_count(0)


# A knight goes two squares and then one: the arrow turns at the end of the two.
@pytest.mark.parametrize(
    ("target", "corner"), [("f3", "g3"), ("e2", "e1")], ids=["ranks", "files"]
)
def test_the_arrow_of_a_knight_move_is_bent_after_two_squares(board, target, corner):
    right_drag(board, "g1", target)

    path = arrows(board).locator("path.arrow-line")
    sync_api.expect(path).to_have_count(1)
    turn = path.evaluate(
        """path => {
            const [, , x, y] = path.getAttribute("d").match(/-?[\\d.]+/g)
            const point = new DOMPoint(x, y).matrixTransform(path.getScreenCTM())
            return [point.x, point.y]
        }"""
    )
    assert turn == pytest.approx(centre(board, corner), abs=1)
    assert paint(path, "fill") == "none"


def test_the_preview_shows_again_for_the_next_arrow_to_the_same_square(board):
    right_drag(board, "e2", "e4")

    # Straight from the square beside it: a square passed on the way would be previewed
    # in between.
    board.mouse.move(*centre(board, "d4"))
    board.mouse.down(button="right")
    board.mouse.move(*centre(board, "e4"), steps=5)

    sync_api.expect(arrows(board)).to_have_count(2)
    board.mouse.up(button="right")
