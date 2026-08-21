Tak. Najlepiej zrobić **mały silnik szachowy w Pythonie**, ale nie pisać generatora legalnych ruchów od zera — do tego użyjemy biblioteki `chess`. Aktualny pakiet na PyPI instaluje się jako `pip install chess`; obsługuje planszę, legalne ruchy, maty itd., a całą logikę silnika napiszemy sami. 

Zrobiłem wersję, w której możesz porównać trzy poziomy:

1. **zwykły minimax/negamax** – przegląda wszystko,
2. **alpha-beta** – ten sam wynik, ale odrzuca niepotrzebne gałęzie,
3. **alpha-beta + quiescence + sortowanie ruchów** – już przypomina prosty klasyczny silnik szachowy.

### Instalacja

```bash
python -m pip install chess
```

Zapisz poniższy program jako np. `retro_chess.py`.

```python
import chess
import time
import math


# =========================================================
# PARAMETRY SILNIKA
# =========================================================

MATE = 100000

PIECE_VALUE = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}


# Proste tablice pozycyjne.
# Indeks 0 = a1, 63 = h8.
PAWN_TABLE = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10,-20,-20, 10, 10,  5,
     5, -5,-10,  0,  0,-10, -5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5,  5, 10, 25, 25, 10,  5,  5,
    10, 10, 20, 30, 30, 20, 10, 10,
    50, 50, 50, 50, 50, 50, 50, 50,
     0,  0,  0,  0,  0,  0,  0,  0,
]

KNIGHT_TABLE = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]

BISHOP_TABLE = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]

ROOK_TABLE = [
     0,  0,  5, 10, 10,  5,  0,  0,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     5, 10, 10, 10, 10, 10, 10,  5,
     0,  0,  0,  5,  5,  0,  0,  0,
]

QUEEN_TABLE = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -10,  5,  5,  5,  5,  5,  0,-10,
      0,  0,  5,  5,  5,  5,  0, -5,
     -5,  0,  5,  5,  5,  5,  0, -5,
    -10,  0,  5,  5,  5,  5,  0,-10,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20,
]

KING_TABLE = [
     20, 30, 10,  0,  0, 10, 30, 20,
     20, 20,  0,  0,  0,  0, 20, 20,
    -10,-20,-20,-20,-20,-20,-20,-10,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
]

TABLES = {
    chess.PAWN: PAWN_TABLE,
    chess.KNIGHT: KNIGHT_TABLE,
    chess.BISHOP: BISHOP_TABLE,
    chess.ROOK: ROOK_TABLE,
    chess.QUEEN: QUEEN_TABLE,
    chess.KING: KING_TABLE,
}


# =========================================================
# STATYSTYKI
# =========================================================

nodes = 0
cutoffs = 0


def reset_stats():
    global nodes, cutoffs
    nodes = 0
    cutoffs = 0


# =========================================================
# OCENA POZYCJI
# =========================================================

def evaluate_white(board):
    """
    Wynik z punktu widzenia białych.
    + = dobrze dla białych
    - = dobrze dla czarnych
    """

    score = 0

    for square, piece in board.piece_map().items():

        value = PIECE_VALUE[piece.piece_type]
        table = TABLES[piece.piece_type]

        if piece.color == chess.WHITE:
            positional = table[square]
            score += value + positional
        else:
            mirrored = chess.square_mirror(square)
            positional = table[mirrored]
            score -= value + positional

    return score


def evaluate(board):
    """
    Ocena z punktu widzenia gracza, który właśnie ma ruch.
    Potrzebne dla negamax.
    """

    score = evaluate_white(board)

    if board.turn == chess.WHITE:
        return score
    else:
        return -score


# =========================================================
# SORTOWANIE RUCHÓW
# =========================================================

def move_score(board, move):

    score = 0

    # Promocja
    if move.promotion:
        score += 10000 + PIECE_VALUE[move.promotion]

    # Bicie - MVV/LVA
    if board.is_capture(move):

        victim = board.piece_at(move.to_square)
        attacker = board.piece_at(move.from_square)

        victim_value = 100

        if victim:
            victim_value = PIECE_VALUE[victim.piece_type]

        attacker_value = PIECE_VALUE[attacker.piece_type]

        score += 5000 + victim_value - attacker_value // 10

    # Szach
    if board.gives_check(move):
        score += 1000

    return score


def ordered_moves(board):
    return sorted(
        list(board.legal_moves),
        key=lambda m: move_score(board, m),
        reverse=True
    )


# =========================================================
# 1. ZWYKŁY NEGAMAX
# =========================================================

def negamax_plain(board, depth, ply=0):

    global nodes
    nodes += 1

    if board.is_checkmate():
        return -MATE + ply

    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    if depth == 0:
        return evaluate(board)

    best = -math.inf

    for move in board.legal_moves:

        board.push(move)

        score = -negamax_plain(
            board,
            depth - 1,
            ply + 1
        )

        board.pop()

        if score > best:
            best = score

    return best


# =========================================================
# 2. ALPHA-BETA
# =========================================================

def negamax_alpha_beta(board, depth, alpha, beta, ply=0):

    global nodes, cutoffs
    nodes += 1

    if board.is_checkmate():
        return -MATE + ply

    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    if depth == 0:
        return evaluate(board)

    best = -math.inf

    for move in ordered_moves(board):

        board.push(move)

        score = -negamax_alpha_beta(
            board,
            depth - 1,
            -beta,
            -alpha,
            ply + 1
        )

        board.pop()

        if score > best:
            best = score

        if score > alpha:
            alpha = score

        if alpha >= beta:
            cutoffs += 1
            break

    return best


# =========================================================
# 3. QUIESCENCE SEARCH
# =========================================================

def quiescence(board, alpha, beta, qdepth=0):

    global nodes, cutoffs
    nodes += 1

    if board.is_checkmate():
        return -MATE + qdepth

    if board.is_stalemate():
        return 0

    # zabezpieczenie przed zbyt głębokim szukaniem
    if qdepth >= 6:
        return evaluate(board)

    in_check = board.is_check()

    if not in_check:

        stand_pat = evaluate(board)

        if stand_pat >= beta:
            return beta

        if stand_pat > alpha:
            alpha = stand_pat

    moves = []

    for move in board.legal_moves:

        if (
            in_check
            or board.is_capture(move)
            or move.promotion
        ):
            moves.append(move)

    moves.sort(
        key=lambda m: move_score(board, m),
        reverse=True
    )

    for move in moves:

        board.push(move)

        score = -quiescence(
            board,
            -beta,
            -alpha,
            qdepth + 1
        )

        board.pop()

        if score >= beta:
            cutoffs += 1
            return beta

        if score > alpha:
            alpha = score

    return alpha


def negamax_strong(board, depth, alpha, beta, ply=0):

    global nodes, cutoffs
    nodes += 1

    if board.is_checkmate():
        return -MATE + ply

    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    if depth == 0:
        return quiescence(
            board,
            alpha,
            beta
        )

    best = -math.inf

    for move in ordered_moves(board):

        board.push(move)

        score = -negamax_strong(
            board,
            depth - 1,
            -beta,
            -alpha,
            ply + 1
        )

        board.pop()

        if score > best:
            best = score

        if score > alpha:
            alpha = score

        if alpha >= beta:
            cutoffs += 1
            break

    return best


# =========================================================
# WYBÓR NAJLEPSZEGO RUCHU
# =========================================================

def find_best_move(board, depth, engine_type):

    reset_stats()

    start = time.perf_counter()

    best_move = None
    best_score = -math.inf

    alpha = -math.inf
    beta = math.inf

    moves = (
        ordered_moves(board)
        if engine_type >= 2
        else list(board.legal_moves)
    )

    for move in moves:

        board.push(move)

        if engine_type == 1:

            score = -negamax_plain(
                board,
                depth - 1
            )

        elif engine_type == 2:

            score = -negamax_alpha_beta(
                board,
                depth - 1,
                -beta,
                -alpha
            )

        else:

            score = -negamax_strong(
                board,
                depth - 1,
                -beta,
                -alpha
            )

        board.pop()

        if score > best_score:
            best_score = score
            best_move = move

        if engine_type >= 2:
            alpha = max(alpha, score)

    elapsed = time.perf_counter() - start

    nps = nodes / elapsed if elapsed > 0 else 0

    return (
        best_move,
        best_score,
        nodes,
        cutoffs,
        elapsed,
        nps
    )


# =========================================================
# TEST ALGORYTMÓW NA TEJ SAMEJ POZYCJI
# =========================================================

def benchmark(board, depth=3):

    print()
    print("==========================================")
    print("PORÓWNANIE ALGORYTMÓW")
    print("==========================================")

    names = {
        1: "zwykły Negamax",
        2: "Alpha-Beta",
        3: "Alpha-Beta + quiescence"
    }

    for engine_type in (1, 2, 3):

        result = find_best_move(
            board.copy(),
            depth,
            engine_type
        )

        move, score, n, c, elapsed, nps = result

        print()
        print(names[engine_type])
        print("----------------------------")
        print("najlepszy ruch :", move)
        print("ocena          :", score / 100)
        print("węzły          :", f"{n:,}")
        print("odcięcia       :", f"{c:,}")
        print("czas           :", f"{elapsed:.3f} s")
        print("pozycji/s      :", f"{nps:,.0f}")


# =========================================================
# GRA CZŁOWIEK - KOMPUTER
# =========================================================

def play():

    board = chess.Board()

    print("""
===========================================
       RETRO PYTHON CHESS ENGINE
===========================================

Silniki:

1 - zwykły minimax/negamax
2 - alpha-beta
3 - alpha-beta + quiescence

Polecam:
1 -> depth 3
2 -> depth 4
3 -> depth 4 lub 5

Ruchy wpisuj np.:

e4
Nf3
Bc4
O-O

Dodatkowe polecenia:

test
quit
""")

    engine_type = int(
        input("Wybierz silnik [1/2/3]: ")
    )

    depth = int(
        input("Głębokość: ")
    )

    while not board.is_game_over(claim_draw=True):

        print()
        print(board)
        print()

        # --------------------------------------
        # CZŁOWIEK - białe
        # --------------------------------------

        while True:

            user_input = input(
                "Twój ruch: "
            ).strip()

            if user_input == "quit":
                return

            if user_input == "test":
                benchmark(board, 3)
                continue

            try:

                move = board.parse_san(user_input)

                board.push(move)
                break

            except ValueError:

                print(
                    "Nieprawidłowy ruch."
                )

        if board.is_game_over(claim_draw=True):
            break

        # --------------------------------------
        # KOMPUTER
        # --------------------------------------

        print()
        print("Komputer myśli...")

        result = find_best_move(
            board,
            depth,
            engine_type
        )

        move, score, n, c, elapsed, nps = result

        san = board.san(move)

        print()
        print("Ruch komputera:", san)
        print("Ocena:", f"{score / 100:+.2f}")
        print("Przeszukano:", f"{n:,}", "pozycji")
        print("Alpha-beta odcięło:", f"{c:,}", "gałęzi")
        print("Czas:", f"{elapsed:.2f}", "s")
        print("Prędkość:", f"{nps:,.0f}", "pozycji/s")

        board.push(move)

    print()
    print(board)

    print()
    print("KONIEC GRY")
    print(board.outcome(claim_draw=True))


if __name__ == "__main__":
    play()
```

Uruchom:

```bash
python retro_chess.py
```

### Najciekawszy eksperyment

Najpierw wybierz:

```text
Wybierz silnik [1/2/3]: 1
Głębokość: 3
```

Zagraj:

```text
e4
```

Program zacznie liczyć.

Potem uruchom ponownie:

```text
Wybierz silnik [1/2/3]: 2
Głębokość: 3
```

I również:

```text
e4
```

Oba algorytmy powinny znaleźć ruch podobnej jakości, ale zobaczysz zasadniczą różnicę w:

```text
Przeszukano: 8,432 pozycji
```

w porównaniu z np.:

```text
Przeszukano: 2,117 pozycji
Alpha-beta odcięło: 286 gałęzi
```

Liczby oczywiście będą zależeć od pozycji.

## A jeszcze ciekawsze jest polecenie `test`

Podczas swojej tury wpisz:

```text
test
```

Program uruchomi **wszystkie trzy algorytmy na dokładnie tej samej pozycji**.

Dostaniesz coś w rodzaju:

```text
PORÓWNANIE ALGORYTMÓW

zwykły Negamax
----------------------------
najlepszy ruch : g8f6
ocena          : 0.05
węzły          : 18,442
odcięcia       : 0
czas           : 0.42 s

Alpha-Beta
----------------------------
najlepszy ruch : g8f6
ocena          : 0.05
węzły          : 3,912
odcięcia       : 482
czas           : 0.10 s

Alpha-Beta + quiescence
----------------------------
najlepszy ruch : g8f6
ocena          : 0.10
węzły          : 6,330
odcięcia       : 817
czas           : 0.17 s
```

I tutaj naprawdę widać, **co robili programiści ZX Spectrum**.

### Dlaczego alpha-beta jest tak ważne?

Załóżmy bardzo orientacyjnie, że mamy średnio 30 legalnych ruchów.

Bez optymalizacji:

```text
depth 1     30
depth 2     900
depth 3     27 000
depth 4     810 000
depth 5     24 300 000
depth 6     729 000 000
```

Czyli jeden dodatkowy półruch powoduje gigantyczny wzrost.

Alpha-beta mówi mniej więcej:

```text
mam już wariant dający +500

sprawdzam następny wariant

po kilku ruchach widzę,
że przeciwnik może zrobić coś,
co da maksymalnie +100

STOP.

Nie ma sensu analizować reszty tej gałęzi.
```

I właśnie to robi ten fragment:

```python
if alpha >= beta:
    cutoffs += 1
    break
```

To kilka linijek kodu, które potrafią zmniejszyć liczbę obliczeń **wielokrotnie**.

## A `quiescence` robi jeszcze coś sprytnego

Wyobraź sobie:

```text
biały hetman bije czarną wieżę
```

Silnik dochodzi do końca depth i widzi:

```text
SUPER!
Wygrałem wieżę.
+500
```

Tyle że ruch dalej:

```text
czarny pion bije hetmana
```

i faktycznie ruch był fatalny.

Quiescence mówi:

> Nie kończ analizy w środku wymiany figur.

Dlatego na końcu zwykłego drzewa sprawdza jeszcze:

```python
board.is_capture(move)
```

oraz promocje i odpowiedzi na szacha.

To była jedna z podstawowych technik klasycznych programów szachowych.

### Pobaw się głębokością

Najbardziej pouczające będzie:

| depth | czego się spodziewać |
|---:|---|
| 1 | fatalna gra |
| 2 | widzi proste bicia |
| 3 | zaczyna grać sensownie |
| 4 | już interesujące |
| 5 | może być całkiem niewygodnym przeciwnikiem |
| 6 | Python może długo liczyć |

Nie przywiązywałbym jednak konkretnego Elo do tych poziomów. Siła zależy ogromnie od funkcji oceny, kontroli czasu, pozycji i sprzętu.

Co istotne, **ten program jest koncepcyjnie znacznie bliższy szachom z ZX Spectrum niż Stockfishowi**. Nie ma sieci neuronowej, bazy debiutów, tablic transpozycji ani zaawansowanej selekcji. Ma przede wszystkim:

**generowanie ruchów → ocena → minimax/negamax → alpha-beta → quiescence.**

I to już wystarcza, żeby zobaczyć, skąd brała się pozornie zaskakująca inteligencja komputerów 8-bitowych.

Następnym ciekawym krokiem byłoby dodanie **trybu „ZX Spectrum”**, np. ograniczenia silnika do około **kilkuset/kilku tysięcy analizowanych pozycji na sekundę i bardzo małej pamięci**, a potem rozegranie partii przeciwko niemu. Wtedy można mniej więcej poczuć, co dawał dobrze napisany silnik na Z80.