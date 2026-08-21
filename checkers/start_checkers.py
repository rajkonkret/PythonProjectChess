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


# ============================================================
# STATYSTYKI SILNIKA
# ============================================================

nodes = 0
cutoffs = 0
plain_nodes = 0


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


# ============================================================
# NAZWY PÓL
# ============================================================

def square_name(r, c):

    return f"{chr(ord('a') + c)}{8 - r}"


# ============================================================
# TWORZENIE PLANSZY
# ============================================================

def initial_board():

    board = [
        [EMPTY for _ in range(8)]
        for _ in range(8)
    ]

    # komputer
    for r in range(3):

        for c in range(8):

            if (r + c) % 2 == 1:
                board[r][c] = AI_MAN

    # człowiek
    for r in range(5, 8):

        for c in range(8):

            if (r + c) % 2 == 1:
                board[r][c] = HUMAN_MAN

    return board


def copy_board(board):

    return [
        row[:]
        for row in board
    ]


# ============================================================
# INFORMACJE O FIGURACH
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


# ============================================================
# KIERUNKI RUCHU
# ============================================================

def move_dirs(piece):

    # człowiek idzie do góry planszy

    if piece == HUMAN_MAN:

        return [
            (-1, -1),
            (-1, 1)
        ]

    # komputer idzie w dół

    if piece == AI_MAN:

        return [
            (1, -1),
            (1, 1)
        ]

    # damki mogą w obie strony

    return [
        (-1, -1),
        (-1, 1),
        (1, -1),
        (1, 1)
    ]


# ============================================================
# PROMOCJA DO DAMKI
# ============================================================

def promotion_row(player, row):

    if player == HUMAN:
        return row == 0

    return row == 7


# ============================================================
# WYŚWIETLANIE PLANSZY
# ============================================================

def print_board(board):

    print()

    print("    a b c d e f g h")
    print("   +----------------+")

    for r in range(8):

        print(
            f" {8-r} |",
            end=" "
        )

        for c in range(8):

            print(
                board[r][c],
                end=" "
            )

        print(
            f"| {8-r}"
        )

    print("   +----------------+")
    print("    a b c d e f g h")

    print()

    print("w = Twój pion")
    print("W = Twoja damka")

    print("b = pion komputera")
    print("B = damka komputera")

    print()


# ============================================================
# GENEROWANIE WIELOKROTNYCH BIĆ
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

        path = (
            (r, c),
        )

    results = []

    found = False

    captured_set = set(
        captured
    )

    for dr, dc in move_dirs(piece):

        middle_r = r + dr
        middle_c = c + dc

        landing_r = r + 2 * dr
        landing_c = c + 2 * dc

        # czy pola istnieją?

        if not (
            0 <= middle_r < 8
            and 0 <= middle_c < 8
            and 0 <= landing_r < 8
            and 0 <= landing_c < 8
        ):
            continue

        middle_piece = board[
            middle_r
        ][
            middle_c
        ]

        # musi być figura przeciwnika

        if owner(middle_piece) is None:
            continue

        if owner(middle_piece) == player:
            continue

        # nie możemy zbić tej samej figury drugi raz

        if (
            middle_r,
            middle_c
        ) in captured_set:

            continue

        # pole za figurą musi być wolne

        if board[
            landing_r
        ][
            landing_c
        ] != EMPTY:

            continue

        found = True

        new_board = copy_board(
            board
        )

        # przesuwamy figurę

        new_board[r][c] = EMPTY

        new_board[
            landing_r
        ][
            landing_c
        ] = piece

        new_path = (
            path
            + (
                (
                    landing_r,
                    landing_c
                ),
            )
        )

        new_captured = (
            captured
            + (
                (
                    middle_r,
                    middle_c
                ),
            )
        )

        # ----------------------------------------
        # pion osiąga ostatni rząd
        # koniec sekwencji bicia
        # ----------------------------------------

        if (
            not is_king(piece)
            and promotion_row(
                player,
                landing_r
            )
        ):

            results.append(
                Move(
                    new_path,
                    new_captured
                )
            )

            continue

        # ----------------------------------------
        # sprawdzamy dalsze bicie
        # ----------------------------------------

        results.extend(

            capture_sequences(
                new_board,
                landing_r,
                landing_c,
                piece,
                player,
                new_path,
                new_captured
            )

        )

    # jeśli nie ma dalszego bicia,
    # zapisujemy cały ruch

    if not found and captured:

        results.append(

            Move(
                path,
                captured
            )

        )

    return results


# ============================================================
# GENEROWANIE WSZYSTKICH LEGALNYCH RUCHÓW
# ============================================================

def generate_moves(
    board,
    player
):

    captures = []

    # --------------------------------------------
    # NAJPIERW SZUKAMY BIĆ
    # --------------------------------------------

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

    # jeśli istnieje bicie,
    # zwykłe ruchy są zabronione

    if captures:

        return captures

    # --------------------------------------------
    # ZWYKŁE RUCHY
    # --------------------------------------------

    moves = []

    for r in range(8):

        for c in range(8):

            piece = board[r][c]

            if owner(piece) != player:
                continue

            for dr, dc in move_dirs(piece):

                new_r = r + dr
                new_c = c + dc

                if not (
                    0 <= new_r < 8
                    and 0 <= new_c < 8
                ):
                    continue

                if board[
                    new_r
                ][
                    new_c
                ] != EMPTY:

                    continue

                moves.append(

                    Move(
                        (
                            (r, c),
                            (new_r, new_c)
                        )
                    )

                )

    return moves


# ============================================================
# WYKONANIE RUCHU
# ============================================================

def apply_move(
    board,
    move
):

    new_board = copy_board(
        board
    )

    start_r, start_c = move.path[0]

    end_r, end_c = move.path[-1]

    piece = new_board[
        start_r
    ][
        start_c
    ]

    player = owner(piece)

    # usuwamy figurę ze starego pola

    new_board[
        start_r
    ][
        start_c
    ] = EMPTY

    # usuwamy zbite figury

    for r, c in move.captures:

        new_board[r][c] = EMPTY

    # --------------------------------------------
    # PROMOCJA
    # --------------------------------------------

    if (
        piece == HUMAN_MAN
        and promotion_row(
            HUMAN,
            end_r
        )
    ):

        piece = HUMAN_KING

    elif (
        piece == AI_MAN
        and promotion_row(
            AI,
            end_r
        )
    ):

        piece = AI_KING

    # ustawiamy figurę

    new_board[
        end_r
    ][
        end_c
    ] = piece

    return new_board


# ============================================================
# FUNKCJA OCENY POZYCJI
# ============================================================

def evaluate(board):

    score = 0

    for r in range(8):

        for c in range(8):

            piece = board[r][c]

            if piece == EMPTY:
                continue

            # ------------------------------------
            # WARTOŚĆ MATERIALNA
            # ------------------------------------

            if piece == AI_MAN:

                score += 100

                # im bliżej promocji,
                # tym lepiej

                score += r * 4

            elif piece == HUMAN_MAN:

                score -= 100

                score -= (
                    7 - r
                ) * 4

            elif piece == AI_KING:

                score += 180

            elif piece == HUMAN_KING:

                score -= 180

            # ------------------------------------
            # CENTRUM PLANSZY
            # ------------------------------------

            if (
                2 <= r <= 5
                and 2 <= c <= 5
            ):

                if owner(piece) == AI:

                    score += 6

                else:

                    score -= 6

            # ------------------------------------
            # KRAWĘDŹ
            #
            # figura na brzegu jest trudniejsza
            # do zbicia
            # ------------------------------------

            if c in (0, 7):

                if owner(piece) == AI:

                    score += 3

                else:

                    score -= 3

    return score


# ============================================================
# SORTOWANIE RUCHÓW
#
# bardzo pomaga Alpha-Beta
# ============================================================

def move_order_score(
    board,
    move,
    player
):

    score = 0

    # dużo bić = sprawdź wcześniej

    score += (
        len(move.captures)
        * 1000
    )

    start_r, start_c = move.path[0]

    end_r, end_c = move.path[-1]

    piece = board[
        start_r
    ][
        start_c
    ]

    # promocja

    if (
        not is_king(piece)
        and promotion_row(
            player,
            end_r
        )
    ):

        score += 500

    # centrum

    if (
        2 <= end_r <= 5
        and 2 <= end_c <= 5
    ):

        score += 20

    return score


def ordered_moves(
    board,
    player
):

    return sorted(

        generate_moves(
            board,
            player
        ),

        key=lambda move:
        move_order_score(
            board,
            move,
            player
        ),

        reverse=True

    )


# ============================================================
# PRZECIWNIK
# ============================================================

def opponent(player):

    if player == AI:

        return HUMAN

    return AI


# ============================================================
# MINIMAX + ALPHA-BETA
# ============================================================

def alphabeta(
    board,
    depth,
    alpha,
    beta,
    player,
    ply=0
):

    global nodes
    global cutoffs

    nodes += 1

    moves = ordered_moves(
        board,
        player
    )

    # --------------------------------------------
    # BRAK RUCHÓW = PRZEGRANA
    # --------------------------------------------

    if not moves:

        if player == AI:

            return (
                -WIN_SCORE
                + ply
            )

        else:

            return (
                WIN_SCORE
                - ply
            )

    # --------------------------------------------
    # KONIEC GŁĘBOKOŚCI
    # --------------------------------------------

    if depth == 0:

        return evaluate(
            board
        )

    # ========================================================
    # KOMPUTER - MAX
    # ========================================================

    if player == AI:

        value = -math.inf

        for move in moves:

            new_board = apply_move(
                board,
                move
            )

            value = max(

                value,

                alphabeta(
                    new_board,
                    depth - 1,
                    alpha,
                    beta,
                    HUMAN,
                    ply + 1
                )

            )

            alpha = max(
                alpha,
                value
            )

            # ====================================
            # ALPHA-BETA PRUNING
            # ====================================

            if alpha >= beta:

                cutoffs += 1

                break

        return value

    # ========================================================
    # CZŁOWIEK - MIN
    # ========================================================

    else:

        value = math.inf

        for move in moves:

            new_board = apply_move(
                board,
                move
            )

            value = min(

                value,

                alphabeta(
                    new_board,
                    depth - 1,
                    alpha,
                    beta,
                    AI,
                    ply + 1
                )

            )

            beta = min(
                beta,
                value
            )

            # ====================================
            # ALPHA-BETA PRUNING
            # ====================================

            if alpha >= beta:

                cutoffs += 1

                break

        return value


# ============================================================
# NAJLEPSZY RUCH KOMPUTERA
# ============================================================

def best_ai_move(
    board,
    depth
):

    global nodes
    global cutoffs

    nodes = 0
    cutoffs = 0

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
            depth - 1,
            alpha,
            beta,
            HUMAN,
            1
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
        elapsed
    )


# ============================================================
# ZWYKŁY MINIMAX
#
# tylko do eksperymentu porównawczego
# ============================================================

def minimax_plain(
    board,
    depth,
    player,
    ply=0
):

    global plain_nodes

    plain_nodes += 1

    moves = generate_moves(
        board,
        player
    )

    # brak ruchów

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

    if depth == 0:

        return evaluate(
            board
        )

    scores = []

    for move in moves:

        new_board = apply_move(
            board,
            move
        )

        score = minimax_plain(
            new_board,
            depth - 1,
            opponent(player),
            ply + 1
        )

        scores.append(
            score
        )

    if player == AI:

        return max(
            scores
        )

    return min(
        scores
    )


# ============================================================
# PORÓWNANIE MINIMAX VS ALPHA-BETA
# ============================================================

def benchmark(
    board,
    depth=4
):

    global plain_nodes

    print()
    print("=" * 60)
    print(
        f"TEST ALGORYTMÓW — GŁĘBOKOŚĆ {depth}"
    )
    print("=" * 60)

    # --------------------------------------------
    # ZWYKŁY MINIMAX
    # --------------------------------------------

    plain_nodes = 0

    start = time.perf_counter()

    best_plain = None

    best_plain_score = -math.inf

    for move in generate_moves(
        board,
        AI
    ):

        new_board = apply_move(
            board,
            move
        )

        score = minimax_plain(
            new_board,
            depth - 1,
            HUMAN,
            1
        )

        if score > best_plain_score:

            best_plain_score = score

            best_plain = move

    plain_time = (
        time.perf_counter()
        - start
    )

    # --------------------------------------------
    # ALPHA-BETA
    # --------------------------------------------

    (
        best_ab,
        score_ab,
        ab_nodes,
        ab_cutoffs,
        ab_time
    ) = best_ai_move(
        board,
        depth
    )

    print()

    print("ZWYKŁY MINIMAX")
    print("-" * 40)

    print(
        "ruch:",
        best_plain
    )

    print(
        "ocena:",
        best_plain_score
    )

    print(
        "węzły:",
        f"{plain_nodes:,}"
    )

    print(
        "czas:",
        f"{plain_time:.4f} s"
    )

    print()

    print("ALPHA-BETA")
    print("-" * 40)

    print(
        "ruch:",
        best_ab
    )

    print(
        "ocena:",
        score_ab
    )

    print(
        "węzły:",
        f"{ab_nodes:,}"
    )

    print(
        "odcięcia:",
        f"{ab_cutoffs:,}"
    )

    print(
        "czas:",
        f"{ab_time:.4f} s"
    )

    if plain_nodes:

        saved = (
            1
            - ab_nodes
            / plain_nodes
        ) * 100

        print()

        print(
            "Alpha-Beta przeanalizowało "
            f"{saved:.1f}% mniej węzłów."
        )

    print()


# ============================================================
# WYBÓR RUCHU CZŁOWIEKA
# ============================================================

def choose_human_move(
    board,
    engine_depth
):

    moves = generate_moves(
        board,
        HUMAN
    )

    if not moves:

        return None

    print(
        "Legalne ruchy:"
    )

    for i, move in enumerate(
        moves,
        1
    ):

        print(
            f"{i:2}. {move}"
        )

    while True:

        text = input(
            "\nTwój ruch "
            "(numer / c3-d4 / c3xe5xg7 / test / q): "
        )

        text = (
            text
            .strip()
            .lower()
        )

        # ----------------------------------------
        # WYJŚCIE
        # ----------------------------------------

        if text in (
            "q",
            "quit",
            "exit"
        ):

            raise SystemExit

        # ----------------------------------------
        # TEST ALGORYTMÓW
        # ----------------------------------------

        if text == "test":

            benchmark(
                board,
                min(
                    4,
                    engine_depth
                )
            )

            continue

        # ----------------------------------------
        # NUMER RUCHU
        # ----------------------------------------

        if text.isdigit():

            index = (
                int(text)
                - 1
            )

            if (
                0
                <= index
                < len(moves)
            ):

                return moves[index]

        # ----------------------------------------
        # ZAPIS ALGEBRAICZNY
        # ----------------------------------------

        normalized = text.replace(
            " ",
            ""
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
    engine_depth
):

    board = initial_board()

    player = HUMAN

    no_progress = 0

    print()

    print("=" * 60)

    print(
        "WARCABY 8x8"
    )

    print(
        "English draughts / American checkers"
    )

    print("=" * 60)

    print()

    print(
        "Ty grasz białymi: w"
    )

    print(
        "Komputer gra czarnymi: b"
    )

    print()

    print(
        "Bicie jest obowiązkowe."
    )

    print(
        "Przykład ruchu:"
    )

    print(
        "c3-d4"
    )

    print()

    print(
        "Przykład bicia:"
    )

    print(
        "c3xe5"
    )

    print()

    print(
        "Wielokrotne bicie:"
    )

    print(
        "c3xe5xg7"
    )

    print()

    print(
        "Podczas swojej tury wpisz:"
    )

    print(
        "test"
    )

    print(
        "aby porównać Minimax i Alpha-Beta."
    )

    print()

    print(
        f"Głębokość AI: {engine_depth}"
    )

    while True:

        print_board(
            board
        )

        legal_moves = generate_moves(
            board,
            player
        )

        # ----------------------------------------
        # KONIEC GRY
        # ----------------------------------------

        if not legal_moves:

            if player == HUMAN:

                print(
                    "Nie masz legalnego ruchu."
                )

                print(
                    "KOMPUTER WYGRYWA."
                )

            else:

                print(
                    "Komputer nie ma legalnego ruchu."
                )

                print(
                    "WYGRYWASZ!"
                )

            return

        # prosty bezpiecznik przed
        # nieskończoną grą damek

        if no_progress >= 100:

            print(
                "REMIS:"
            )

            print(
                "100 półruchów bez bicia "
                "i ruchu zwykłym pionem."
            )

            return

        # ====================================================
        # CZŁOWIEK
        # ====================================================

        if player == HUMAN:

            move = choose_human_move(
                board,
                engine_depth
            )

            start_r, start_c = move.path[0]

            moving_piece = board[
                start_r
            ][
                start_c
            ]

            board = apply_move(
                board,
                move
            )

            print()

            print(
                "Zagrałeś:",
                move
            )

            if (
                move.captures
                or not is_king(
                    moving_piece
                )
            ):

                no_progress = 0

            else:

                no_progress += 1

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
                elapsed
            ) = best_ai_move(
                board,
                engine_depth
            )

            start_r, start_c = (
                move.path[0]
            )

            moving_piece = board[
                start_r
            ][
                start_c
            ]

            print()

            print(
                "Ruch komputera:",
                move
            )

            print()

            print(
                "Ocena pozycji:",
                f"{score:+.0f}"
            )

            print(
                "Przeszukane węzły:",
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

                speed = (
                    searched_nodes
                    / elapsed
                )

                print(
                    "Prędkość:",
                    f"{speed:,.0f}",
                    "pozycji/s"
                )

            board = apply_move(
                board,
                move
            )

            if (
                move.captures
                or not is_king(
                    moving_piece
                )
            ):

                no_progress = 0

            else:

                no_progress += 1

            player = HUMAN


# ============================================================
# START PROGRAMU
# ============================================================

if __name__ == "__main__":

    try:

        depth_text = input(
            "Głębokość komputera "
            "[polecam 6]: "
        )

        if depth_text.strip():

            ENGINE_DEPTH = int(
                depth_text
            )

        else:

            ENGINE_DEPTH = 6

    except ValueError:

        ENGINE_DEPTH = 6

    ENGINE_DEPTH = max(
        1,
        min(
            10,
            ENGINE_DEPTH
        )
    )

    play(
        ENGINE_DEPTH
    )