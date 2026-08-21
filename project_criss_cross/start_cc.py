import math
import time


EMPTY = " "
HUMAN = "X"
AI = "O"

minimax_nodes = 0
alphabeta_nodes = 0
cutoffs = 0


# ============================================================
# WYŚWIETLANIE PLANSZY
# ============================================================

def print_board(board):
    print()

    for row in range(3):
        start = row * 3

        print(
            f" {board[start]} | "
            f"{board[start + 1]} | "
            f"{board[start + 2]}"
        )

        if row < 2:
            print("---+---+---")

    print()


def print_help():
    print("""
Numery pól:

 1 | 2 | 3
---+---+---
 4 | 5 | 6
---+---+---
 7 | 8 | 9

Ty grasz: X
Komputer: O
""")


# ============================================================
# SPRAWDZANIE STANU GRY
# ============================================================

def winner(board):

    winning_lines = [
        (0, 1, 2),
        (3, 4, 5),
        (6, 7, 8),

        (0, 3, 6),
        (1, 4, 7),
        (2, 5, 8),

        (0, 4, 8),
        (2, 4, 6),
    ]

    for a, b, c in winning_lines:

        if (
            board[a] != EMPTY
            and board[a] == board[b]
            and board[b] == board[c]
        ):
            return board[a]

    return None


def board_full(board):
    return EMPTY not in board


def game_score(board, depth):

    win = winner(board)

    if win == AI:
        return 10 - depth

    if win == HUMAN:
        return depth - 10

    return 0


# ============================================================
# ZWYKŁY MINIMAX
# ============================================================

def minimax(board, maximizing, depth=0):

    global minimax_nodes
    minimax_nodes += 1

    win = winner(board)

    if win is not None:
        return game_score(board, depth)

    if board_full(board):
        return 0

    # ------------------------------------------
    # RUCH KOMPUTERA
    # ------------------------------------------

    if maximizing:

        best_score = -math.inf

        for i in range(9):

            if board[i] == EMPTY:

                board[i] = AI

                score = minimax(
                    board,
                    False,
                    depth + 1
                )

                board[i] = EMPTY

                best_score = max(
                    best_score,
                    score
                )

        return best_score

    # ------------------------------------------
    # RUCH CZŁOWIEKA
    # ------------------------------------------

    else:

        best_score = math.inf

        for i in range(9):

            if board[i] == EMPTY:

                board[i] = HUMAN

                score = minimax(
                    board,
                    True,
                    depth + 1
                )

                board[i] = EMPTY

                best_score = min(
                    best_score,
                    score
                )

        return best_score


# ============================================================
# MINIMAX + ALPHA-BETA
# ============================================================

def alphabeta(
    board,
    maximizing,
    alpha,
    beta,
    depth=0
):

    global alphabeta_nodes
    global cutoffs

    alphabeta_nodes += 1

    win = winner(board)

    if win is not None:
        return game_score(board, depth)

    if board_full(board):
        return 0

    # ========================================================
    # KOMPUTER - MAX
    # ========================================================

    if maximizing:

        best_score = -math.inf

        for i in range(9):

            if board[i] == EMPTY:

                board[i] = AI

                score = alphabeta(
                    board,
                    False,
                    alpha,
                    beta,
                    depth + 1
                )

                board[i] = EMPTY

                best_score = max(
                    best_score,
                    score
                )

                alpha = max(
                    alpha,
                    best_score
                )

                # --------------------------------
                # ALPHA-BETA PRUNING
                # --------------------------------

                if beta <= alpha:

                    cutoffs += 1

                    break

        return best_score

    # ========================================================
    # CZŁOWIEK - MIN
    # ========================================================

    else:

        best_score = math.inf

        for i in range(9):

            if board[i] == EMPTY:

                board[i] = HUMAN

                score = alphabeta(
                    board,
                    True,
                    alpha,
                    beta,
                    depth + 1
                )

                board[i] = EMPTY

                best_score = min(
                    best_score,
                    score
                )

                beta = min(
                    beta,
                    best_score
                )

                # --------------------------------
                # ALPHA-BETA PRUNING
                # --------------------------------

                if beta <= alpha:

                    cutoffs += 1

                    break

        return best_score


# ============================================================
# SZUKANIE RUCHU - ZWYKŁY MINIMAX
# ============================================================

def best_move_minimax(board):

    global minimax_nodes

    minimax_nodes = 0

    best_score = -math.inf
    best_move = None

    start = time.perf_counter()

    for i in range(9):

        if board[i] == EMPTY:

            board[i] = AI

            score = minimax(
                board,
                False,
                1
            )

            board[i] = EMPTY

            if score > best_score:

                best_score = score
                best_move = i

    elapsed = time.perf_counter() - start

    return (
        best_move,
        best_score,
        minimax_nodes,
        elapsed
    )


# ============================================================
# SZUKANIE RUCHU - ALPHA-BETA
# ============================================================

def best_move_alphabeta(board):

    global alphabeta_nodes
    global cutoffs

    alphabeta_nodes = 0
    cutoffs = 0

    best_score = -math.inf
    best_move = None

    alpha = -math.inf
    beta = math.inf

    start = time.perf_counter()

    for i in range(9):

        if board[i] == EMPTY:

            board[i] = AI

            score = alphabeta(
                board,
                False,
                alpha,
                beta,
                1
            )

            board[i] = EMPTY

            if score > best_score:

                best_score = score
                best_move = i

            alpha = max(
                alpha,
                best_score
            )

    elapsed = time.perf_counter() - start

    return (
        best_move,
        best_score,
        alphabeta_nodes,
        cutoffs,
        elapsed
    )


# ============================================================
# ANALIZA WSZYSTKICH MOŻLIWYCH RUCHÓW
# ============================================================

def show_move_analysis(board):

    print()
    print("Oceny możliwych ruchów komputera:")
    print()

    for i in range(9):

        if board[i] == EMPTY:

            board[i] = AI

            score = alphabeta(
                board,
                False,
                -math.inf,
                math.inf,
                1
            )

            board[i] = EMPTY

            print(
                f"pole {i + 1}: "
                f"ocena {score:+}"
            )


# ============================================================
# RUCH KOMPUTERA
# ============================================================

def computer_move(board):

    print()
    print("========================================")
    print("KOMPUTER ANALIZUJE")
    print("========================================")

    # ------------------------------------------
    # ZWYKŁY MINIMAX
    # ------------------------------------------

    (
        minimax_move,
        minimax_score,
        min_nodes,
        min_time
    ) = best_move_minimax(board.copy())

    # ------------------------------------------
    # ALPHA-BETA
    # ------------------------------------------

    (
        ab_move,
        ab_score,
        ab_nodes,
        ab_cutoffs,
        ab_time
    ) = best_move_alphabeta(board.copy())

    print()
    print("ZWYKŁY MINIMAX")
    print("----------------------------------------")
    print("Najlepsze pole :", minimax_move + 1)
    print("Ocena          :", minimax_score)
    print("Pozycji        :", f"{min_nodes:,}")
    print("Czas           :", f"{min_time:.6f} s")

    print()
    print("ALPHA-BETA")
    print("----------------------------------------")
    print("Najlepsze pole :", ab_move + 1)
    print("Ocena          :", ab_score)
    print("Pozycji        :", f"{ab_nodes:,}")
    print("Odciętych gałęzi:", f"{ab_cutoffs:,}")
    print("Czas           :", f"{ab_time:.6f} s")

    # ------------------------------------------
    # OSZCZĘDNOŚĆ
    # ------------------------------------------

    if min_nodes > 0:

        saved = (
            1 - ab_nodes / min_nodes
        ) * 100

        print()
        print(
            "Alpha-Beta sprawdziło "
            f"{saved:.1f}% mniej pozycji."
        )

    print()

    return ab_move


# ============================================================
# GRA
# ============================================================

def play():

    board = [EMPTY] * 9

    print()
    print("========================================")
    print("       KÓŁKO I KRZYŻYK - MINIMAX")
    print("========================================")

    print_help()

    while True:

        print_board(board)

        # ====================================================
        # CZŁOWIEK
        # ====================================================

        while True:

            try:

                move = int(
                    input("Twój ruch [1-9]: ")
                ) - 1

                if move < 0 or move > 8:
                    print("Wybierz numer 1-9.")
                    continue

                if board[move] != EMPTY:
                    print("To pole jest już zajęte.")
                    continue

                break

            except ValueError:

                print(
                    "Wpisz liczbę od 1 do 9."
                )

        board[move] = HUMAN

        # ====================================================
        # CZY CZŁOWIEK WYGRAŁ?
        # ====================================================

        if winner(board) == HUMAN:

            print_board(board)

            print("WYGRAŁEŚ!")

            break

        if board_full(board):

            print_board(board)

            print("REMIS.")

            break

        # ====================================================
        # KOMPUTER
        # ====================================================

        move = computer_move(board)

        board[move] = AI

        print(
            f"Komputer stawia O na polu "
            f"{move + 1}."
        )

        # ====================================================
        # CZY KOMPUTER WYGRAŁ?
        # ====================================================

        if winner(board) == AI:

            print_board(board)

            print("KOMPUTER WYGRAŁ.")

            break

        if board_full(board):

            print_board(board)

            print("REMIS.")

            break
5

# ============================================================
# START
# ============================================================

if __name__ == "__main__":
    play()