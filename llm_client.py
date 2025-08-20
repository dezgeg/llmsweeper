#!/usr/bin/env python3
"""
LLM Minesweeper Client
Uses litellm to let an LLM play minesweeper autonomously
"""

import socket
import json
import sys
import argparse
import time
from litellm import completion

class MinesweeperLLMClient:
    def __init__(self, model_name, host='localhost', port=8888):
        self.model_name = model_name
        self.host = host
        self.port = port
        self.sock = None
        self.move_count = 0
        self.max_moves = 100  # Prevent infinite loops
    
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
    
    def format_board_for_llm(self, board):
        """Format board in the specified coordinate format for LLM"""
        board_str = ""
        for r in range(len(board)):
            row_parts = []
            for c in range(len(board[r])):
                row_parts.append(f"{r},{c} {board[r][c]}")
            board_str += " | ".join(row_parts) + "\n"
        return board_str.strip()
    
    def get_llm_move(self, board, game_state):
        """Get next move from LLM"""
        board_display = self.format_board_for_llm(board)
        
        system_prompt = """You are playing Minesweeper. The board is a 9x9 grid with 10 hidden mines.

Board symbols:
- . = Unrevealed cell
- F = Flagged cell (you think there's a mine)
- # = Revealed empty cell (0 adjacent mines)
- 1-8 = Revealed numbered cell (shows count of adjacent mines)
- * = Mine (only visible when game ends)

Rules:
1. Opening a cell with a mine ends the game (loss)
2. Opening a cell with no adjacent mines reveals all connected empty areas
3. You win by revealing all non-mine cells
4. You can flag cells you think contain mines

Your response must be EXACTLY in one of these formats:
- "open <row>,<col>" (e.g., "open 4,5")
- "flag <row>,<col>" (e.g., "flag 2,3")

Choose coordinates from 0-8 for both row and column.
Be strategic: use numbers to deduce mine locations, flag suspected mines, and open safe cells."""

        user_prompt = f"""Current board state:
{board_display}

Move #{self.move_count + 1}. What's your next move?"""

        try:
            print(f"DEBUG: Calling LLM with model: {self.model_name}")
            print(f"DEBUG: System prompt length: {len(system_prompt)}")
            print(f"DEBUG: User prompt length: {len(user_prompt)}")
            
            response = completion(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            print(f"DEBUG: Raw response: {response}")
            print(f"DEBUG: Response type: {type(response)}")
            
            if response is None:
                print("DEBUG: Response is None!")
                return None
                
            if not hasattr(response, 'choices'):
                print(f"DEBUG: Response has no 'choices' attribute. Available attributes: {dir(response)}")
                return None
                
            if not response.choices:
                print("DEBUG: Response.choices is empty!")
                return None
                
            choice = response.choices[0]
            print(f"DEBUG: First choice: {choice}")
            print(f"DEBUG: Choice type: {type(choice)}")
            
            if not hasattr(choice, 'message'):
                print(f"DEBUG: Choice has no 'message' attribute. Available attributes: {dir(choice)}")
                return None
                
            message = choice.message
            print(f"DEBUG: Message: {message}")
            print(f"DEBUG: Message type: {type(message)}")
            
            if not hasattr(message, 'content'):
                print(f"DEBUG: Message has no 'content' attribute. Available attributes: {dir(message)}")
                return None
                
            content = message.content
            print(f"DEBUG: Content: {content}")
            print(f"DEBUG: Content type: {type(content)}")
            
            if content is None:
                print("DEBUG: Content is None!")
                return None
            
            move = content.strip().lower()
            print(f"LLM move: {move}")
            return move
            
        except Exception as e:
            print(f"Error getting LLM response: {e}")
            print(f"DEBUG: Exception type: {type(e)}")
            import traceback
            print(f"DEBUG: Full traceback:")
            traceback.print_exc()
            return None
    
    def parse_move(self, move_str):
        """Parse LLM move string into action and coordinates"""
        move_str = move_str.strip().lower()
        
        if move_str.startswith("open "):
            coord_str = move_str[5:]
            coords = self.parse_coordinates(coord_str)
            if coords:
                return "open", coords
        elif move_str.startswith("flag "):
            coord_str = move_str[5:]
            coords = self.parse_coordinates(coord_str)
            if coords:
                return "flag", coords
        
        return None, None
    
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
        """Main game loop for LLM player"""
        if not self.connect():
            return
        
        print(f"Starting autonomous minesweeper game with model: {self.model_name}")
        print("=" * 50)
        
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
            print("Current board:")
            print(self.format_board_for_llm(board))
            
            if game_over:
                if won:
                    print("*** LLM WON THE GAME! ***")
                else:
                    print("*** LLM hit a mine and lost! ***")
                break
            
            # Get move from LLM
            move_str = self.get_llm_move(board, response)
            if not move_str:
                print("Failed to get move from LLM, trying fallback...")
                # Fallback: try to open a random unrevealed cell
                fallback_moves = []
                for r in range(len(board)):
                    for c in range(len(board[r])):
                        if board[r][c] == ".":
                            fallback_moves.append(f"open {r},{c}")
                
                if fallback_moves:
                    import random
                    move_str = random.choice(fallback_moves)
                    print(f"Using fallback move: {move_str}")
                else:
                    print("No fallback moves available")
                    break
            
            action, coords = self.parse_move(move_str)
            if not action or not coords:
                print(f"Invalid move format from LLM: {move_str}")
                break
            
            row, col = coords
            print(f"Executing: {action} at ({row},{col})")
            
            # Send move to server
            response = self.send_request({"action": action, "row": row, "col": col})
            if not response:
                print("Failed to communicate with server")
                break
            
            if not response.get("success", False):
                print(f"Server rejected move: {response.get('message', 'Unknown error')}")
                break
            
            self.move_count += 1
            time.sleep(1)  # Small delay to make it easier to follow
        
        if self.move_count >= self.max_moves:
            print(f"Game ended after {self.max_moves} moves (limit reached)")
        
        if self.sock:
            self.sock.close()

def main():
    parser = argparse.ArgumentParser(description='LLM Minesweeper Client')
    parser.add_argument('model', help='Model name for litellm (e.g., gpt-3.5-turbo, claude-3-sonnet-20240229)')
    parser.add_argument('--host', default='localhost', help='Server host (default: localhost)')
    parser.add_argument('--port', type=int, default=8888, help='Server port (default: 8888)')
    
    args = parser.parse_args()
    
    client = MinesweeperLLMClient(args.model, args.host, args.port)
    try:
        client.play()
    except KeyboardInterrupt:
        print("\nGame interrupted by user")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
