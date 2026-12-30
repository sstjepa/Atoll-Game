# Copyright (c) 2025-2026 sstjepa
# SPDX-License-Identifier: MIT

import random
import time
from itertools import compress
from operator import add
from typing import Tuple, List, Optional, Set, Dict, TYPE_CHECKING
from collections import defaultdict

if TYPE_CHECKING:
    from game import AtollGame

from enums import Player

# The search numbers the players 0 and 1 and the empty fields from 0, so it can use them as list indices
PLAYERS = (Player.BLACK, Player.WHITE)

# Connected stones of one player: bit mask of the fields next to them, bit mask of the islands they link,
# number of stones without the islands
Chain = Tuple[int, int, int]

# What the search knows about the stones of one player: chains, best path score, longest chain, number of chains
# that are not just an island, sum of the values of single stones, whether the player has won.
# A move replaces the whole tuple, so it is undone by putting the previous one back.
Side = Tuple[List[Chain], int, int, int, float, bool]


def _calculate_path_score(best_path: int, min_to_win: int) -> int:
    proximity_score = 5000 if best_path >= min_to_win else 200 * best_path ** 2
    return best_path * 300 + proximity_score


def _get_aspiration_window(current_depth: int, prev_score: float, window_size: int = 50) -> Tuple[float, float]:
    if current_depth > 1 and abs(prev_score) < 5000:
        return prev_score - window_size, prev_score + window_size
    return float('-inf'), float('inf')


def _get_tt_flag(eval_score: float, original_alpha: float, original_beta: float) -> str:
    if eval_score <= original_alpha:
        return 'UPPER'
    elif eval_score >= original_beta:
        return 'LOWER'
    else:
        return 'EXACT'


def _print_search_statistics(ai_player: Player, best_move: Tuple[int, int],
                             best_score: float, completed_depth: int, max_depth: int, elapsed: float):
    if __debug__:
        print(
            f"AI ({ai_player.value}) chose move: {best_move} | score: {best_score:.1f} | depth: {completed_depth}/{max_depth} | time: {elapsed:.2f}s")


class SearchCancelled(Exception):
    pass


class AtollAI:
    def __init__(self, game: 'AtollGame'):
        self.game = game

        self.directions = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]

        # In the order of game.get_available_moves
        self.fields: List[Tuple[int, int]] = [pos for pos in game.valid_positions if pos not in game.island_positions]
        self.field_indices = {pos: field for field, pos in enumerate(self.fields)}
        self._neighbors: List[int] = [self._neighbor_mask([pos]) for pos in self.fields]

        self._init_zobrist()
        self.transposition_table: Dict[int, Tuple[float, int, Optional[int], str]] = {}

        self._position_values: List[float] = []
        self._precompute_position_values()

        self.killer_moves: Dict[int, List[int]] = defaultdict(list)

        self.history_table: List[List[int]] = [[0] * len(self.fields) for _ in PLAYERS]

        self._island_adjacent_positions: Dict[int, Set[Tuple[int, int]]] = {}
        self._precompute_island_adjacency()

        self._stone_values: List[List[float]] = [self._calculate_stone_values(player) for player in PLAYERS]
        self._path_scores = [_calculate_path_score(best_path, game.min_islands_to_win)
                             for best_path in range(game.num_islands + 1)]
        self._links: Dict[int, Tuple[int, bool]] = {}

        self._sync_with_game()

        self.nodes_searched = 0
        self.pruning_count = 0
        self.tt_hits = 0

        # Set from another thread to stop a search, which then raises SearchCancelled
        self.cancelled = False

    def _neighbor_mask(self, positions: List[Tuple[int, int]]) -> int:
        mask = 0
        for q, r in positions:
            for dq, dr in self.directions:
                field = self.field_indices.get((q + dq, r + dr))
                if field is not None:
                    mask |= 1 << field
        return mask

    def _init_zobrist(self):
        rng = random.Random(42)
        self.zobrist_table = [[rng.getrandbits(64) for _ in self.fields] for _ in PLAYERS]

    def _sync_with_game(self):
        """Reads the position from the game. The search then changes only its own copy."""
        self.current_hash = 0
        self.free = [True] * len(self.fields)
        self.sides: List[Side] = []
        for player in PLAYERS:
            islands = [(self._neighbor_mask(nodes), 1 << island_idx, 0)
                       for island_idx, (owner, nodes) in enumerate(self.game.islands) if owner == player]
            self.sides.append((islands, 1, 0, 0, 0.0, False))

        for field, pos in enumerate(self.fields):
            if self.game.board[pos] != Player.EMPTY:
                self._make_move_fast(field, PLAYERS.index(self.game.board[pos]))

    def _precompute_position_values(self):
        for q, r in self.fields:
            dist = (abs(q) + abs(r) + abs(-q - r)) / 2

            value = max(0, 10 - dist * 2)

            island_adj_count = 0
            for dq, dr in self.directions:
                neighbor = (q + dq, r + dr)
                if neighbor in self.game.island_positions:
                    island_adj_count += 1
                    value += 5

            if island_adj_count >= 2:
                value += 15

            self._position_values.append(value + island_adj_count * 100)

    def _precompute_island_adjacency(self):
        for island_idx, (player, nodes) in enumerate(self.game.islands):
            adjacent = set()
            for pos in nodes:
                q, r = pos
                for dq, dr in self.directions:
                    neighbor = (q + dq, r + dr)
                    if (neighbor in self.game.valid_positions and
                            neighbor not in self.game.island_positions):
                        adjacent.add(neighbor)
            self._island_adjacent_positions[island_idx] = adjacent

    def _calculate_stone_values(self, player: Player) -> List[float]:
        """What a stone of the player on each field adds to the score by itself, regardless of its chain."""
        values = []
        for pos in self.fields:
            value = 5.0
            for island_idx, adjacent_positions in self._island_adjacent_positions.items():
                if pos in adjacent_positions:
                    value += 15 if self.game.islands[island_idx][0] == player else 20

            q, r = pos
            dist_from_center = (abs(q) + abs(r) + abs(-q - r)) / 2
            value += max(0, 5 - dist_from_center) * 8
            values.append(value)
        return values

    def _get_links(self, islands: int) -> Tuple[int, bool]:
        """Best path score of a chain that links these islands, and whether it wins."""
        if islands not in self._links:
            indices = {idx for idx in range(self.game.num_islands) if islands >> idx & 1}
            self._links[islands] = self._get_best_path_score(indices), self.game.links_enough_islands(indices)
        return self._links[islands]

    def _get_best_path_score(self, connected_island_indices: Set[int]) -> int:
        if len(connected_island_indices) < 2:
            return len(connected_island_indices)

        best_score = 0
        indices_list = list(connected_island_indices)

        for i in range(len(indices_list)):
            for j in range(i + 1, len(indices_list)):
                idx1 = indices_list[i]
                idx2 = indices_list[j]

                total_islands = self.game.num_islands
                diff = abs(idx1 - idx2)
                path1_len = diff + 1
                path2_len = total_islands - diff + 1

                score = min(path1_len, path2_len)

                if score > best_score:
                    best_score = score

        return best_score

    def evaluate_game(self, player: Player) -> float:
        self._sync_with_game()
        return self._evaluate(PLAYERS.index(player))

    def _evaluate(self, player: int) -> float:
        _, best_path, longest_chain, chain_count, stone_values, _ = self.sides[player]
        score = self._path_scores[best_path] + longest_chain * 10 + chain_count * 5 + stone_values

        opponent_chains, best_path, longest_chain, chain_count, stone_values, _ = self.sides[1 - player]
        score -= self._path_scores[best_path] + longest_chain * 10 + chain_count * 5 + stone_values

        return score + (len(opponent_chains) - 1) * 25

    def _order_moves(self, player: int, tt_best_move: Optional[int] = None, depth_level: int = 0) -> List[int]:
        scores = list(map(add, self._position_values, self.history_table[player]))

        if tt_best_move is not None:
            scores[tt_best_move] += 100000
        for move in self.killer_moves.get(depth_level, []):
            if move != tt_best_move:
                scores[move] += 50000

        return sorted(self._get_available_moves(), key=scores.__getitem__, reverse=True)

    def _get_available_moves(self) -> List[int]:
        return list(compress(range(len(self.fields)), self.free))

    def _update_killer_move(self, move: int, depth_level: int):
        if move not in self.killer_moves[depth_level]:
            self.killer_moves[depth_level].insert(0, move)
            if len(self.killer_moves[depth_level]) > 2:
                self.killer_moves[depth_level].pop()

    def _update_history(self, move: int, player: int, depth: int):
        self.history_table[player][move] += depth ** 2

    def _make_move_fast(self, field: int, player: int):
        """Places a stone and joins the chains it touches. The other chains stay the same."""
        chains, best_path, longest_chain, chain_count, stone_values, won = self.sides[player]
        bit = 1 << field
        neighbors, islands, length = self._neighbors[field], 0, 1

        separate = []
        for chain in chains:
            if chain[0] & bit:
                neighbors |= chain[0]
                islands |= chain[1]
                if chain[2]:
                    length += chain[2]
                    chain_count -= 1
            else:
                separate.append(chain)
        separate.append((neighbors, islands, length))

        path, wins = self._get_links(islands)
        self.sides[player] = (separate, max(best_path, path), max(longest_chain, length), chain_count + 1,
                              stone_values + self._stone_values[player][field], won or wins)
        self.free[field] = False
        self.current_hash ^= self.zobrist_table[player][field]

    def _undo_move_fast(self, field: int, player: int, previous_side: Side):
        self.sides[player] = previous_side
        self.free[field] = True
        self.current_hash ^= self.zobrist_table[player][field]

    def _check_transposition_table(self, depth: int, alpha: float, beta: float) -> Optional[
        Tuple[Optional[int], float]]:
        tt_entry = self.transposition_table.get(self.current_hash)
        if tt_entry is None:
            return None

        tt_score, tt_depth, tt_best_move, tt_flag = tt_entry
        self.tt_hits += 1

        if tt_depth >= depth and (
                tt_flag == 'EXACT'
                or (tt_flag == 'LOWER' and tt_score >= beta)
                or (tt_flag == 'UPPER' and tt_score <= alpha)
        ):
            return tt_best_move, tt_score

        return None

    def _check_terminal_state(self, depth: int, ai_player: int) -> Optional[Tuple[Optional[int], float]]:
        if self.sides[ai_player][5]:
            return None, 10000.0 + depth

        if self.sides[1 - ai_player][5]:
            return None, -10000.0 - depth

        if True not in self.free:
            return None, 0.0

        return (None, self._evaluate(ai_player)) if depth == 0 else None

    def _store_tt_entry(self, eval_score: float, depth: int, best_move: Optional[int],
                        original_alpha: float, original_beta: float):
        flag = _get_tt_flag(eval_score, original_alpha, original_beta)
        self.transposition_table[self.current_hash] = (eval_score, depth, best_move, flag)

    def _search_maximizing(self, ordered_moves: List[int], depth: int,
                           alpha: float, beta: float, ai_player: int,
                           root_depth: int, current_depth_level: int) -> Tuple[Optional[int], float, float]:
        max_eval = float('-inf')
        best_move = ordered_moves[0] if ordered_moves else None

        for move in ordered_moves:
            previous_side = self.sides[ai_player]
            self._make_move_fast(move, ai_player)
            _, eval_score = self._minimax(depth - 1, alpha, beta, False, ai_player, root_depth)
            self._undo_move_fast(move, ai_player, previous_side)

            if eval_score > max_eval:
                max_eval = eval_score
                best_move = move

            alpha = max(alpha, eval_score)
            if beta <= alpha:
                self.pruning_count += 1
                self._update_killer_move(move, current_depth_level)
                self._update_history(move, ai_player, depth)
                break

        return best_move, max_eval, alpha

    def _search_minimizing(self, ordered_moves: List[int], depth: int,
                           alpha: float, beta: float, ai_player: int, opponent: int,
                           root_depth: int, current_depth_level: int) -> Tuple[Optional[int], float, float]:
        min_eval = float('inf')
        best_move = ordered_moves[0] if ordered_moves else None

        for move in ordered_moves:
            previous_side = self.sides[opponent]
            self._make_move_fast(move, opponent)
            _, eval_score = self._minimax(depth - 1, alpha, beta, True, ai_player, root_depth)
            self._undo_move_fast(move, opponent, previous_side)

            if eval_score < min_eval:
                min_eval = eval_score
                best_move = move

            beta = min(beta, eval_score)
            if beta <= alpha:
                self.pruning_count += 1
                self._update_killer_move(move, current_depth_level)
                self._update_history(move, opponent, depth)
                break

        return best_move, min_eval, beta

    def _minimax(self, depth: int, alpha: float, beta: float,
                 maximizing_player: bool, ai_player: int,
                 root_depth: int = 0) -> Tuple[Optional[int], float]:
        if self.cancelled:
            raise SearchCancelled
        self.nodes_searched += 1

        tt_result = self._check_transposition_table(depth, alpha, beta)
        if tt_result is not None:
            return tt_result

        opponent = 1 - ai_player
        current_player = ai_player if maximizing_player else opponent
        current_depth_level = root_depth - depth

        terminal_result = self._check_terminal_state(depth, ai_player)
        if terminal_result is not None:
            return terminal_result

        tt_entry = self.transposition_table.get(self.current_hash)
        tt_best_move = tt_entry[2] if tt_entry is not None else None

        ordered_moves = self._order_moves(current_player, tt_best_move, current_depth_level)

        original_alpha = alpha
        original_beta = beta

        if maximizing_player:
            best_move, eval_score, _ = self._search_maximizing(
                ordered_moves, depth, alpha, beta, ai_player, root_depth, current_depth_level
            )
        else:
            best_move, eval_score, _ = self._search_minimizing(
                ordered_moves, depth, alpha, beta, ai_player, opponent, root_depth, current_depth_level
            )

        self._store_tt_entry(eval_score, depth, best_move, original_alpha, original_beta)

        return best_move, eval_score

    def _initialize_search_state(self):
        self.nodes_searched = 0
        self.pruning_count = 0
        self.tt_hits = 0

        if len(self.transposition_table) > 100000:
            self.transposition_table.clear()

        self.killer_moves.clear()

        self.history_table = [[value // 2 for value in values] for values in self.history_table]

    def _search_with_aspiration_window(self, current_depth: int, alpha: float, beta: float,
                                       ai_player: int) -> Tuple[Optional[int], float]:
        move, score = self._minimax(
            depth=current_depth,
            alpha=alpha,
            beta=beta,
            maximizing_player=True,
            ai_player=ai_player,
            root_depth=current_depth
        )

        if score <= alpha or score >= beta:
            move, score = self._minimax(
                depth=current_depth,
                alpha=float('-inf'),
                beta=float('inf'),
                maximizing_player=True,
                ai_player=ai_player,
                root_depth=current_depth
            )

        return move, score

    def get_best_move(self, depth: int = 4, time_limit: float = 10.0) -> Optional[Tuple[int, int]]:
        self._sync_with_game()
        ai_player = PLAYERS.index(self.game.current_player)
        start_time = time.time()

        self._initialize_search_state()

        best_move = None
        best_score = float('-inf')
        completed_depth = 0
        prev_score = 0

        for current_depth in range(1, depth + 1):
            elapsed = time.time() - start_time
            if elapsed >= time_limit:
                if __debug__:
                    print(f"  Time ran out at depth {current_depth}")
                break

            alpha, beta = _get_aspiration_window(current_depth, prev_score)

            move, score = self._search_with_aspiration_window(current_depth, alpha, beta, ai_player)

            if move is not None:
                best_move = self.fields[move]
                best_score = score
                prev_score = score
                completed_depth = current_depth

            if best_score >= 9000:
                if __debug__:
                    print(f"  Winning move found at depth {current_depth}!")
                break

        elapsed = time.time() - start_time
        if best_move:
            _print_search_statistics(self.game.current_player, best_move, best_score, completed_depth, depth, elapsed)

        return best_move

    def get_move_evaluation(self, move: Tuple[int, int], player: Player,
                            depth: int = 3) -> float:
        self._sync_with_game()

        field, player_idx = self.field_indices[move], PLAYERS.index(player)
        previous_side = self.sides[player_idx]
        self._make_move_fast(field, player_idx)

        _, score = self._minimax(
            depth=depth,
            alpha=float('-inf'),
            beta=float('inf'),
            maximizing_player=(player == self.game.current_player),
            ai_player=PLAYERS.index(self.game.current_player),
            root_depth=depth
        )

        self._undo_move_fast(field, player_idx, previous_side)

        return score

    def suggest_top_moves(self, n: int = 5, depth: int = 3) -> List[Tuple[Tuple[int, int], float]]:
        moves = self.game.get_available_moves()
        player = self.game.current_player

        evaluations = []
        for move in moves:
            score = self.get_move_evaluation(move, player, depth)
            evaluations.append((move, score))

        evaluations.sort(key=lambda x: x[1], reverse=True)

        return evaluations[:n]
