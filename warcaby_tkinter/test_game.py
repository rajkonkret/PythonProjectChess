import unittest
from game import *
from engine import Engine

def board_with(items):
    b=[[EMPTY]*8 for _ in range(8)]
    for r,c,p in items: b[r][c]=p
    return tuple(map(tuple,b))

class RulesTests(unittest.TestCase):
    def test_initial_position(self):
        b=initial_board(); self.assertEqual(len(legal_moves(b,WHITE)),7)
    def test_capture_is_mandatory(self):
        b=board_with([(5,0,WM),(4,1,BM),(5,4,WM)])
        moves=legal_moves(b,WHITE); self.assertTrue(moves); self.assertTrue(all(m.captures for m in moves))
    def test_multiple_capture(self):
        b=board_with([(6,1,WM),(5,2,BM),(3,4,BM)])
        m=legal_moves(b,WHITE)[0]; self.assertEqual(len(m.captures),2); self.assertEqual(m.path[-1],(2,5))
    def test_promotion(self):
        b=board_with([(1,2,WM)]); m=next(x for x in legal_moves(b,WHITE) if x.path[-1]==(0,1))
        self.assertEqual(apply_move(b,m)[0][1],WK)
    def test_king_moves_both_ways(self):
        b=board_with([(4,3,WK)]); self.assertEqual(len(legal_moves(b,WHITE)),13)
    def test_flying_king_can_move_far(self):
        b=board_with([(7,0,WK)])
        self.assertIn((2,5), {m.path[-1] for m in legal_moves(b,WHITE)})
    def test_flying_king_can_land_anywhere_behind_capture(self):
        b=board_with([(7,0,WK),(4,3,BM)])
        moves=legal_moves(b,WHITE)
        self.assertEqual({m.path[-1] for m in moves}, {(3,4),(2,5),(1,6),(0,7)})
        self.assertTrue(all(m.captures == ((4,3),) for m in moves))
    def test_flying_king_multiple_capture(self):
        b=board_with([(7,0,WK),(5,2,BM),(2,5,BM)])
        moves=legal_moves(b,WHITE)
        self.assertTrue(any(len(m.captures)==2 for m in moves))
    def test_engine_can_play_white(self):
        b=board_with([(5,0,WM),(2,1,BM)])
        move,info=Engine().best_move(b,1,ai_side=WHITE)
        self.assertIsNotNone(move); self.assertEqual(move.path[0],(5,0))

if __name__ == "__main__": unittest.main()
