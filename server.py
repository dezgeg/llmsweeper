#!/usr/bin/env python3
"""
Minesweeper Server
Handles game logic for a 9x9 grid with 10 mines
"""

import random
import json
import socket
import threading
from typing import List, Tuple, Set

class MinesweeperGame:
    def __init__(self, width=9, height=9, mines=10):
        self.width = width
        self.height = height
        self.mines = mines
        self.board = [[0 for _ in range(width)] for _ in range(height)]
        self.revealed = [[False for _ in range(width)] for _ in range(height)]
        self.flagged = [[False for _ in range(width)] for _ in range(height)]
        self.game_over = False
        self.won = False
        self.mine_positions = set()
        self._place_mines()
        self._calculate_numbers()
    
    def _place_mines(self):
        """Place mines randomly on the board"""
        positions = [(r, c) for r in range(self.height) for c in range(self.width)]
        mine_positions = random.sample(positions, self.mines)
        
        for r, c in mine_positions:
            self.board[r][c] = -1  # -1 represents a mine
            self.mine_positions.add((r, c))
    
    def _calculate_numbers(self):
        """Calculate numbers for each cell based on adjacent mines"""
        for r in range(self.height):
            for c in range(self.width):
                if self.board[r][c] != -1:  # Not a mine
                    count = 0
                    for dr in [-1, 0, 1]:
                        for dc in [-1, 0, 1]:
                            if dr == 0 and dc == 0:
                                continue
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < self.height and 0 <= nc < self.width:
                                if self.board[nr][nc] == -1:
                                    count += 1
                    self.board[r][c] = count
    
    def _flood_fill(self, r, c):
        """Flood fill to reveal connected empty areas"""
        if (r < 0 or r >= self.height or c < 0 or c >= self.width or 
            self.revealed[r][c] or self.flagged[r][c]):
            return
        
        self.revealed[r][c] = True
        
        # If this cell has no adjacent mines, flood fill neighbors
        if self.board[r][c] == 0:
            for dr in [-1, 0, 1]:
                for dc in [-1, 0, 1]:
                    if dr == 0 and dc == 0:
                        continue
                    self._flood_fill(r + dr, c + dc)
    
    def open_cell(self, row, col):
        """Open a cell and return game state"""
        if self.game_over or self.revealed[row][col] or self.flagged[row][col]:
            return {"success": False, "message": "Invalid move"}
        
        if self.board[row][col] == -1:  # Hit a mine
            self.game_over = True
            # Reveal all mines
            for r, c in self.mine_positions:
                self.revealed[r][c] = True
            return {"success": True, "game_over": True, "won": False, "message": "Game Over - Mine hit!"}
        
        self._flood_fill(row, col)
        
        # Check win condition
        revealed_count = sum(sum(row) for row in self.revealed)
        if revealed_count == self.width * self.height - self.mines:
            self.game_over = True
            self.won = True
            return {"success": True, "game_over": True, "won": True, "message": "You won!"}
        
        return {"success": True, "game_over": False, "won": False}
    
    def flag_cell(self, row, col):
        """Flag a cell (or toggle if already flagged)"""
        if self.game_over or self.revealed[row][col]:
            return {"success": False, "message": "Cannot flag revealed cell"}
        
        if self.flagged[row][col]:
            # Already flagged, unflag it
            self.flagged[row][col] = False
            return {"success": True, "message": "Cell unflagged"}
        else:
            # Not flagged, flag it
            self.flagged[row][col] = True
            return {"success": True, "message": "Cell flagged"}
    
    def unflag_cell(self, row, col):
        """Explicitly unflag a cell"""
        if self.game_over or self.revealed[row][col]:
            return {"success": False, "message": "Cannot unflag revealed cell"}
        
        if not self.flagged[row][col]:
            return {"success": False, "message": "Cell is not flagged"}
        
        self.flagged[row][col] = False
        return {"success": True, "message": "Cell unflagged"}
    
    def get_board_state(self):
        """Get current board state for display"""
        board_display = []
        for r in range(self.height):
            row = []
            for c in range(self.width):
                if self.flagged[r][c]:
                    row.append("F")
                elif not self.revealed[r][c]:
                    row.append(".")
                elif self.board[r][c] == -1:
                    row.append("*")
                elif self.board[r][c] == 0:
                    row.append("#")
                else:
                    # Numbers 1-8
                    row.append(str(self.board[r][c]))
            board_display.append(row)
        return board_display

class MinesweeperServer:
    def __init__(self, host='localhost', port=8888):
        self.host = host
        self.port = port
        self.games = {}  # client_id -> game instance
        
    def handle_client(self, conn, addr):
        client_id = f"{addr[0]}:{addr[1]}"
        self.games[client_id] = MinesweeperGame()
        
        try:
            while True:
                data = conn.recv(1024).decode('utf-8')
                if not data:
                    break
                
                try:
                    request = json.loads(data)
                    response = self.process_request(client_id, request)
                    conn.send(json.dumps(response).encode('utf-8'))
                except json.JSONDecodeError:
                    conn.send(json.dumps({"error": "Invalid JSON"}).encode('utf-8'))
                except Exception as e:
                    conn.send(json.dumps({"error": str(e)}).encode('utf-8'))
        finally:
            if client_id in self.games:
                del self.games[client_id]
            conn.close()
    
    def process_request(self, client_id, request):
        game = self.games[client_id]
        action = request.get('action')
        
        if action == 'get_board':
            return {
                "board": game.get_board_state(),
                "game_over": game.game_over,
                "won": game.won
            }
        elif action == 'open':
            row, col = request['row'], request['col']
            result = game.open_cell(row, col)
            result['board'] = game.get_board_state()
            return result
        elif action == 'flag':
            row, col = request['row'], request['col']
            result = game.flag_cell(row, col)
            result['board'] = game.get_board_state()
            return result
        elif action == 'unflag':
            row, col = request['row'], request['col']
            result = game.unflag_cell(row, col)
            result['board'] = game.get_board_state()
            return result
        elif action == 'new_game':
            self.games[client_id] = MinesweeperGame()
            return {
                "board": self.games[client_id].get_board_state(),
                "game_over": False,
                "won": False,
                "message": "New game started"
            }
        else:
            return {"error": "Unknown action"}
    
    def start(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self.host, self.port))
        sock.listen(5)
        
        print(f"Minesweeper server started on {self.host}:{self.port}")
        
        try:
            while True:
                conn, addr = sock.accept()
                print(f"Client connected: {addr}")
                client_thread = threading.Thread(target=self.handle_client, args=(conn, addr))
                client_thread.daemon = True
                client_thread.start()
        except KeyboardInterrupt:
            print("\nServer shutting down...")
        finally:
            sock.close()

if __name__ == "__main__":
    server = MinesweeperServer()
    server.start()