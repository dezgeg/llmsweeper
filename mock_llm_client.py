#!/usr/bin/env python3
"""
Mock LLM Minesweeper Client
Simulates LLM behavior for testing when litellm is not available
"""

import socket
import json
import sys
import argparse
import time
import random

class MockMinesweeperLLMClient:
    def __init__(self, model_name, host='localhost', port=8888):
        self.model_name = model_name
        self.host = host
        self.port = port
        self.sock = None
        self.move_count = 0
        self.max_moves = 50
        self.opened_cells = set()
        self.flagged_cells = set()
    
    def connect(self):
        """Connect to the minesweeper server"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.host, self.port))
            print(f"Connected to minesweeper server at {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"Failed to connect: {e}")
            return False
    
    def send_request(self, request):
        """Send request to server and get response"""
        try:
            self.sock.send(json.dumps(request).encode('utf-8'))
            response = self.sock.recv(4096).decode('utf-8')
            return json.loads(response)
        except Exception as e:
            print(f"Communication error: {e}")
            return None
    
    def format_board_for_display(self, board):
        """Format board for display"""
        board_str = ""
        for r in range(len(board)):
            row_parts = []
            for c in range(len(board[r])):
                row_parts.append(f"{r},{c} {board[r][c]}")
            board_str += " | ".join(row_parts) + "\n"
        return board_str.strip()
    
    def format_board_compact(self, board):
        """Format board as compact ASCII grid for human readability"""
        grid_str = "   0 1 2 3 4 5 6 7 8\n"
        grid_str += "  +-----------------+\n"
        for r in range(len(board)):
            grid_str += f"{r} |"
            for c in range(len(board[r])):
                grid_str += board[r][c] + " "
            grid_str += "|\n"
        grid_str += "  +-----------------+"
        return grid_str
    
    def get_mock_llm_move(self, board):
        """Simulate LLM decision making with simple heuristics and reasoning"""
        # Strategy: 
        # 1. Look for safe cells next to revealed numbers
        # 2. Flag obvious mines
        # 3. Open random unrevealed cells as last resort
        
        safe_moves = []
        flag_moves = []
        random_moves = []
        reasoning = ""
        
        for r in range(len(board)):
            for c in range(len(board[r])):
                cell = board[r][c]
                
                # Skip already processed cells
                if cell in ["F", "*"] or (r, c) in self.opened_cells:
                    continue
                
                if cell == ".":  # Unrevealed cell
                    # Check if it's next to a revealed number
                    adjacent_info = self.get_adjacent_info(board, r, c)
                    
                    if adjacent_info['safe_indicators'] > 0:
                        safe_moves.append((r, c))
                    elif adjacent_info['mine_indicators'] > 0:
                        flag_moves.append((r, c))
                    else:
                        random_moves.append((r, c))
        
        # Check for unflag opportunities (flagged cells that might be safe now)
        unflag_moves = []
        for r in range(len(board)):
            for c in range(len(board[r])):
                if board[r][c] == "F" and (r, c) in self.flagged_cells:
                    # Simple heuristic: if we have many flags, consider unflagging some
                    if len(self.flagged_cells) > 5:
                        unflag_moves.append((r, c))
        
        # Choose move based on priority and generate reasoning
        if unflag_moves and random.random() < 0.2:  # 20% chance to unflag if we have too many flags
            r, c = random.choice(unflag_moves)
            reasoning = f"I have flagged many cells. Reconsidering ({r},{c}) - it might actually be safe. Let me unflag it for now."
            move = f"unflag {r},{c}"
        elif safe_moves:
            r, c = random.choice(safe_moves)
            reasoning = f"I found a relatively safe cell at ({r},{c}) based on adjacent number analysis. It's next to revealed numbers that suggest lower mine probability."
            move = f"open {r},{c}"
        elif flag_moves and len(flag_moves) <= 3:  # Don't flag too many
            r, c = random.choice(flag_moves)
            reasoning = f"Cell ({r},{c}) appears to be a mine based on adjacent high numbers. I should flag it to mark it as dangerous."
            move = f"flag {r},{c}"
        elif random_moves:
            r, c = random.choice(random_moves)
            reasoning = f"No obvious safe or dangerous cells detected. Making an educated guess by opening ({r},{c}) - it's in an area with less revealed information."
            move = f"open {r},{c}"
        else:
            # Fallback: try any unrevealed cell
            for r in range(len(board)):
                for c in range(len(board[r])):
                    if board[r][c] == ".":
                        reasoning = f"Limited options remaining. Opening ({r},{c}) as a last resort move."
                        move = f"open {r},{c}"
                        break
            else:
                reasoning = "No valid moves available. This shouldn't happen in a normal game."
                move = "open 0,0"  # Last resort
        
        # Format as conversational response
        response = f"REASONING: {reasoning}\nMOVE: {move}"
        print(f"\n🤖 Mock LLM Response:")
        print("-" * 50)
        print(response)
        print("-" * 50)
        
        return move
    
    def get_adjacent_info(self, board, row, col):
        """Analyze adjacent cells for decision making"""
        info = {'safe_indicators': 0, 'mine_indicators': 0}
        
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                nr, nc = row + dr, col + dc
                if 0 <= nr < len(board) and 0 <= nc < len(board[0]):
                    cell = board[nr][nc]
                    
                    # If adjacent to a revealed number, it might be safe
                    if cell in ["1", "2", "3", "4", "5", "6", "7", "8"]:
                        # Simple heuristic: lower numbers are safer
                        number = int(cell)
                        if number <= 2:
                            info['safe_indicators'] += 1
                        elif number >= 6:
                            info['mine_indicators'] += 1
                    elif cell == "#":  # Adjacent to empty space is usually safe
                        info['safe_indicators'] += 2
        
        return info
    
    def parse_coordinates(self, coord_str):
        """Parse coordinate string like '1,2' into (row, col)"""
        try:
            parts = coord_str.strip().split(',')
            if len(parts) != 2:
                return None
            row, col = int(parts[0]), int(parts[1])
            if 0 <= row <= 8 and 0 <= col <= 8:
                return row, col
            return None
        except ValueError:
            return None
    
    def play(self):
        """Main game loop for mock LLM player"""
        if not self.connect():
            return
        
        print(f"Starting mock LLM minesweeper game (simulating model: {self.model_name})")
        print("=" * 60)
        
        # Get initial board
        response = self.send_request({"action": "get_board"})
        if not response:
            print("Failed to get initial board state")
            return
        
        while self.move_count < self.max_moves:
            board = response["board"]
            game_over = response.get("game_over", False)
            won = response.get("won", False)
            
            print(f"\nMove #{self.move_count + 1}")
            print("Current board (compact view):")
            print(self.format_board_compact(board))
            print("\nDetailed board:")
            print(self.format_board_for_display(board))
            
            if game_over:
                if won:
                    print("*** MOCK LLM WON THE GAME! ***")
                else:
                    print("*** Mock LLM hit a mine and lost! ***")
                break
            
            # Get move from mock LLM with error handling
            move_str = self.get_mock_llm_move(board)
            print(f"Mock LLM move: {move_str}")
            
            # Parse move with validation
            if move_str.startswith("open "):
                action = "open"
                coord_str = move_str[5:]
            elif move_str.startswith("flag "):
                action = "flag"
                coord_str = move_str[5:]
            elif move_str.startswith("unflag "):
                action = "unflag"
                coord_str = move_str[7:]
            else:
                print(f"❌ Invalid move format from mock LLM: {move_str}")
                print("Mock LLM should provide moves in format: 'action row,col'")
                break
            
            coords = self.parse_coordinates(coord_str)
            if not coords:
                print(f"❌ Invalid coordinates from mock LLM: {coord_str}")
                print("Coordinates should be in format 'row,col' with values 0-8")
                break
            
            row, col = coords
            print(f"Executing: {action} at ({row},{col})")
            
            # Track moves
            if action == "open":
                self.opened_cells.add((row, col))
            elif action == "flag":
                if (row, col) in self.flagged_cells:
                    self.flagged_cells.remove((row, col))
                else:
                    self.flagged_cells.add((row, col))
            
            # Send move to server
            response = self.send_request({"action": action, "row": row, "col": col})
            if not response:
                print("Failed to communicate with server")
                break
            
            if not response.get("success", False):
                error_msg = response.get('message', 'Unknown error')
                print(f"❌ Server rejected move: {error_msg}")
                print("Mock LLM made an invalid game move (this shouldn't happen often)")
                break
            
            self.move_count += 1
            time.sleep(0.5)  # Small delay to make it easier to follow
        
        if self.move_count >= self.max_moves:
            print(f"Game ended after {self.max_moves} moves (limit reached)")
        
        if self.sock:
            self.sock.close()

def main():
    parser = argparse.ArgumentParser(description='Mock LLM Minesweeper Client')
    parser.add_argument('model', help='Model name to simulate (for display purposes)')
    parser.add_argument('--host', default='localhost', help='Server host (default: localhost)')
    parser.add_argument('--port', type=int, default=8888, help='Server port (default: 8888)')
    
    args = parser.parse_args()
    
    client = MockMinesweeperLLMClient(args.model, args.host, args.port)
    try:
        client.play()
    except KeyboardInterrupt:
        print("\nGame interrupted by user")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()