from dataclasses import dataclass
import math
import time


EMPTY = "."

HUMAN_MAN = "w"
HUMAN_KING = "W"

AI_MAN = "b"
AI_KING = "B"

HUMAN = "white"
AI = "black"

WIN_SCORE = 100_000

# Ile maksymalnie dodatkowych poziomów może dostać silnik
MAX_EXTRA_DEPTH = 3

nodes = 0
cutoffs = 0


# ============================================================
# RUCH
# ============================================================

@dataclass(frozen=True)
class Move:
    path: tuple
    captures: tuple = ()

    def __str__(self):
        separator = "x" if self.captures else "-"

        return separator.join(
            square_name(r, c)
            for r, c in self.path
        )


def square_name(r, c):
    return f"{chr(ord('a') + c)}{8 - r}"


# ============================================================
# PLANSZA
# ============================================================

def initial_board():
    board = [
        [EMPTY for _ in range(8)]
        for _ in range(8)
    ]

    for r in range(3):
        for c in range(8):
            if (r + c) % 2 == 1:
                board[r][c] = AI_MAN

    for r in range(5, 8):
        for c in range(8):
            if (r + c) % 2 == 1:
                board[r][c] = HUMAN_MAN

    return board


def copy_board(board):
    return [row[:] for row in board]


# ============================================================
# FIGURY
# ============================================================

def owner(piece):
    if piece in (HUMAN_MAN, HUMAN_KING):
        return HUMAN

    if piece in (AI_MAN, AI_KING):
        return AI

    return None


def is_king(piece):
    return piece in (
        HUMAN_KING,
        AI_KING
    )


def opponent(player):
    return HUMAN if player == AI else AI


# ============================================================
# KIERUNKI
# ============================================================

def move_dirs(piece):
    if piece == HUMAN_MAN:
        return [
            (-1, -1),
            (-1, 1)
        ]

    if piece == AI_MAN:
        return [
            (1, -1),
            (1, 1)
        ]

    return [
        (-1, -1),
        (-1, 1),
        (1, -1),
        (1, 1)
    ]


def promotion_row(player, row):
    if player == HUMAN:
        return row == 0

    return row == 7


# ============================================================
# WYŚWIETLANIE
# ============================================================

def print_board(board):
    print()
    print("    a b c d e f g h")
    print("   +----------------+")

    for r in range(8):
        print(f" {8-r} |", end=" ")

        for c in range(8):
            print(board[r][c], end=" ")

        print(f"| {8-r}")

    print("   +----------------+")
    print("    a b c d e f g h")
    print()


# ============================================================
# BICIA
# ============================================================

def capture_sequences(
    board,
    r,
    c,
    piece,
    player,
    path=None,
    captured=()
):
    if path is None:
        path = ((r, c),)

    results = []
    found = False
    captured_set = set(captured)

    for dr, dc in move_dirs(piece):

        mr = r + dr
        mc = c + dc

        lr = r + 2 * dr
        lc = c + 2 * dc

        if not (
            0 <= mr < 8
            and 0 <= mc < 8
            and 0 <= lr < 8
            and 0 <= lc < 8
        ):
            continue

        middle_piece = board[mr][mc]

        if owner(middle_piece) is None:
            continue

        if owner(middle_piece) == player:
            continue

        if (mr, mc) in captured_set:
            continue

        if board[lr][lc] != EMPTY:
            continue

        found = True

        new_board = copy_board(board)

        new_board[r][c] = EMPTY
        new_board[lr][lc] = piece

        new_path = path + ((lr, lc),)
        new_captured = captured + ((mr, mc),)

        # pion dochodzi do pola promocji:
        # koniec aktualnej sekwencji
        if (
            not is_king(piece)
            and promotion_row(player, lr)
        ):
            results.append(
                Move(new_path, new_captured)
            )
            continue

        results.extend(
            capture_sequences(
                new_board,
                lr,
                lc,
                piece,
                player,
                new_path,
                new_captured
            )
        )

    if not found and captured:
        results.append(
            Move(path, captured)
        )

    return results


# ============================================================
# LEGALNE RUCHY
# ============================================================

def generate_moves(board, player):

    captures = []

    # Najpierw obowiązkowe bicia
    for r in range(8):
        for c in range(8):

            piece = board[r][c]

            if owner(piece) == player:
                captures.extend(
                    capture_sequences(
                        board,
                        r,
                        c,
                        piece,
                        player
                    )
                )

    if captures:
        return captures

    moves = []

    for r in range(8):
        for c in range(8):

            piece = board[r][c]

            if owner(piece) != player:
                continue

            for dr, dc in move_dirs(piece):

                nr = r + dr
                nc = c + dc

                if not (
                    0 <= nr < 8
                    and 0 <= nc < 8
                ):
                    continue

                if board[nr][nc] != EMPTY:
                    continue

                moves.append(
                    Move(
                        (
                            (r, c),
                            (nr, nc)
                        )
                    )
                )

    return moves


# ============================================================
# WYKONANIE RUCHU
# ============================================================

def apply_move(board, move):

    new_board = copy_board(board)

    start_r, start_c = move.path[0]
    end_r, end_c = move.path[-1]

    piece = new_board[start_r][start_c]
    player = owner(piece)

    new_board[start_r][start_c] = EMPTY

    for r, c in move.captures:
        new_board[r][c] = EMPTY

    if (
        piece == HUMAN_MAN
        and promotion_row(HUMAN, end_r)
    ):
        piece = HUMAN_KING

    elif (
        piece == AI_MAN
        and promotion_row(AI, end_r)
    ):
        piece = AI_KING

    new_board[end_r][end_c] = piece

    return new_board


# ============================================================
# OCENA POZYCJI
#
# wynik dodatni = dobrze dla AI
# wynik ujemny = dobrze dla człowieka
# ============================================================

def evaluate(board):

    score = 0

    for r in range(8):
        for c in range(8):

            piece = board[r][c]

            if piece == EMPTY:
                continue

            if piece == AI_MAN:
                score += 100

                # pion bliżej promocji
                score += r * 5

            elif piece == HUMAN_MAN:
                score -= 100
                score -= (7 - r) * 5

            elif piece == AI_KING:
                score += 190

            elif piece == HUMAN_KING:
                score -= 190

            # centrum planszy
            if (
                2 <= r <= 5
                and 2 <= c <= 5
            ):
                if owner(piece) == AI:
                    score += 7
                else:
                    score -= 7

            # krawędź daje pewną ochronę
            if c in (0, 7):
                if owner(piece) == AI:
                    score += 3
                else:
                    score -= 3

    # mobilność
    ai_moves = len(generate_moves(board, AI))
    human_moves = len(generate_moves(board, HUMAN))

    score += (ai_moves - human_moves) * 2

    return score


# ============================================================
# SORTOWANIE RUCHÓW
# ============================================================

def move_order_score(board, move, player):

    score = 0

    # najpierw ruchy bijące
    score += len(move.captures) * 1000

    start_r, start_c = move.path[0]
    end_r, end_c = move.path[-1]

    piece = board[start_r][start_c]

    # promocja
    if (
        not is_king(piece)
        and promotion_row(player, end_r)
    ):
        score += 500

    # centrum
    if (
        2 <= end_r <= 5
        and 2 <= end_c <= 5
    ):
        score += 20

    return score


def ordered_moves(board, player):

    return sorted(
        generate_moves(board, player),

        key=lambda move:
        move_order_score(
            board,
            move,
            player
        ),

        reverse=True
    )


# ============================================================
# DYNAMICZNA GŁĘBOKOŚĆ
# ============================================================

def choose_search_depth(board, base_depth):

    score = evaluate(board)

    extra = 0
    reasons = []

    # ------------------------------------------
    # AI lekko przegrywa
    # ------------------------------------------

    if score < -80:
        extra = 1
        reasons.append("AI przegrywa")

    # ------------------------------------------
    # AI mocno przegrywa
    # ------------------------------------------

    if score < -200:
        extra = 2
        reasons.append("AI mocno przegrywa")

    # ------------------------------------------
    # AI bardzo mocno przegrywa
    # ------------------------------------------

    if score < -400:
        extra = 3
        reasons.append("pozycja krytyczna")

    # ------------------------------------------
    # wymuszone bicie
    # ------------------------------------------

    moves = generate_moves(
        board,
        AI
    )

    if any(move.captures for move in moves):

        extra += 1
        reasons.append("obowiązkowe bicie")

    extra = min(
        extra,
        MAX_EXTRA_DEPTH
    )

    return (
        base_depth + extra,
        score,
        reasons
    )


# ============================================================
# TAKTYCZNE PRZEDŁUŻENIE
#
# działa WEWNĄTRZ drzewa
# ============================================================

def tactical_extension(
    board,
    player,
    depth
):
    """
    Jeśli właśnie doszliśmy do końca głębokości,
    ale pozycja jest taktyczna, pozwalamy silnikowi
    zobaczyć jeszcze jeden poziom.
    """

    if depth > 0:
        return depth

    moves = generate_moves(
        board,
        player
    )

    # Jeżeli jest obowiązkowe bicie,
    # nie kończymy analizy tutaj.
    if any(
        move.captures
        for move in moves
    ):
        return 1

    # promocja w następnym ruchu
    for move in moves:

        start_r, start_c = move.path[0]
        end_r, end_c = move.path[-1]

        piece = board[start_r][start_c]

        if (
            not is_king(piece)
            and promotion_row(
                player,
                end_r
            )
        ):
            return 1

    return 0


# ============================================================
# ALPHA-BETA
# ============================================================

def alphabeta(
    board,
    depth,
    alpha,
    beta,
    player,
    ply=0,
    extensions_left=2
):

    global nodes
    global cutoffs

    nodes += 1

    moves = ordered_moves(
        board,
        player
    )

    # ------------------------------------------
    # BRAK RUCHÓW = PRZEGRANA
    # ------------------------------------------

    if not moves:

        if player == AI:
            return (
                -WIN_SCORE
                + ply
            )

        return (
            WIN_SCORE
            - ply
        )

    # ------------------------------------------
    # KONIEC NORMALNEJ GŁĘBOKOŚCI
    # ------------------------------------------

    if depth <= 0:

        # Czy warto pójść jeszcze trochę dalej?
        if extensions_left > 0:

            extended_depth = tactical_extension(
                board,
                player,
                depth
            )

            if extended_depth > 0:
                depth = extended_depth
                extensions_left -= 1

            else:
                return evaluate(board)

        else:
            return evaluate(board)

    # ========================================================
    # AI = MAX
    # ========================================================

    if player == AI:

        value = -math.inf

        for move in moves:

            new_board = apply_move(
                board,
                move
            )

            score = alphabeta(
                new_board,
                depth - 1,
                alpha,
                beta,
                HUMAN,
                ply + 1,
                extensions_left
            )

            value = max(
                value,
                score
            )

            alpha = max(
                alpha,
                value
            )

            if alpha >= beta:
                cutoffs += 1
                break

        return value

    # ========================================================
    # CZŁOWIEK = MIN
    # ========================================================

    else:

        value = math.inf

        for move in moves:

            new_board = apply_move(
                board,
                move
            )

            score = alphabeta(
                new_board,
                depth - 1,
                alpha,
                beta,
                AI,
                ply + 1,
                extensions_left
            )

            value = min(
                value,
                score
            )

            beta = min(
                beta,
                value
            )

            if alpha >= beta:
                cutoffs += 1
                break

        return value


# ============================================================
# NAJLEPSZY RUCH AI
# ============================================================

def best_ai_move(
    board,
    base_depth
):

    global nodes
    global cutoffs

    nodes = 0
    cutoffs = 0

    (
        search_depth,
        initial_score,
        reasons
    ) = choose_search_depth(
        board,
        base_depth
    )

    start = time.perf_counter()

    moves = ordered_moves(
        board,
        AI
    )

    best_move = None
    best_score = -math.inf

    alpha = -math.inf
    beta = math.inf

    for move in moves:

        new_board = apply_move(
            board,
            move
        )

        score = alphabeta(
            new_board,
            search_depth - 1,
            alpha,
            beta,
            HUMAN,
            1,
            extensions_left=2
        )

        if score > best_score:

            best_score = score
            best_move = move

        alpha = max(
            alpha,
            best_score
        )

    elapsed = (
        time.perf_counter()
        - start
    )

    return (
        best_move,
        best_score,
        nodes,
        cutoffs,
        elapsed,
        search_depth,
        initial_score,
        reasons
    )


# ============================================================
# RUCH CZŁOWIEKA
# ============================================================

def choose_human_move(
    board
):

    moves = generate_moves(
        board,
        HUMAN
    )

    print("Legalne ruchy:")

    for i, move in enumerate(
        moves,
        1
    ):
        print(
            f"{i:2}. {move}"
        )

    while True:

        text = input(
            "\nTwój ruch: "
        ).strip().lower()

        if text in (
            "q",
            "quit",
            "exit"
        ):
            raise SystemExit

        if text.isdigit():

            index = (
                int(text)
                - 1
            )

            if (
                0 <= index < len(moves)
            ):
                return moves[index]

        normalized = (
            text
            .replace(" ", "")
        )

        for move in moves:

            if (
                str(move).lower()
                == normalized
            ):
                return move

        print(
            "Nieprawidłowy ruch."
        )


# ============================================================
# GRA
# ============================================================

def play(
    base_depth=6
):

    board = initial_board()

    player = HUMAN

    print()
    print("=" * 60)
    print("   WARCABY - DYNAMICZNY MINIMAX + ALPHA-BETA")
    print("=" * 60)

    print()
    print(
        f"Podstawowa głębokość: {base_depth}"
    )

    print(
        f"Maks. dodatkowych poziomów: {MAX_EXTRA_DEPTH}"
    )

    while True:

        print_board(
            board
        )

        legal_moves = generate_moves(
            board,
            player
        )

        if not legal_moves:

            if player == HUMAN:
                print(
                    "Komputer wygrał."
                )
            else:
                print(
                    "Wygrałeś!"
                )

            return

        # ====================================================
        # CZŁOWIEK
        # ====================================================

        if player == HUMAN:

            move = choose_human_move(
                board
            )

            board = apply_move(
                board,
                move
            )

            print()
            print(
                "Zagrałeś:",
                move
            )

            player = AI

        # ====================================================
        # KOMPUTER
        # ====================================================

        else:

            print()
            print(
                "Komputer analizuje..."
            )

            (
                move,
                score,
                searched_nodes,
                search_cutoffs,
                elapsed,
                actual_depth,
                initial_score,
                reasons
            ) = best_ai_move(
                board,
                base_depth
            )

            print()
            print("=" * 50)

            print(
                "Ocena przed szukaniem:",
                f"{initial_score:+}"
            )

            print(
                "Bazowa głębokość:",
                base_depth
            )

            print(
                "Rzeczywista głębokość:",
                actual_depth
            )

            if reasons:

                print(
                    "Powody pogłębienia:",
                    ", ".join(reasons)
                )

            else:

                print(
                    "Brak dodatkowego pogłębiania."
                )

            print()

            print(
                "Ruch:",
                move
            )

            print(
                "Ocena po analizie:",
                f"{score:+}"
            )

            print(
                "Węzły:",
                f"{searched_nodes:,}"
            )

            print(
                "Odcięcia Alpha-Beta:",
                f"{search_cutoffs:,}"
            )

            print(
                "Czas:",
                f"{elapsed:.3f} s"
            )

            if elapsed > 0:

                print(
                    "Pozycji/s:",
                    f"{searched_nodes / elapsed:,.0f}"
                )

            print("=" * 50)

            board = apply_move(
                board,
                move
            )

            player = HUMAN


# ============================================================
# START
# ============================================================

if __name__ == "__main__":

    try:

        value = input(
            "Podstawowa głębokość [6]: "
        ).strip()

        if value:
            BASE_DEPTH = int(value)
        else:
            BASE_DEPTH = 6

    except ValueError:
        BASE_DEPTH = 6

    BASE_DEPTH = max(
        1,
        min(BASE_DEPTH, 9)
    )

    play(
        BASE_DEPTH
    )