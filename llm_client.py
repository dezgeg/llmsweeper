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
        self.conversation_history = []  # Track the conversation
    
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
    
    def get_llm_move(self, board, game_state):
        """Get next move from LLM with reasoning"""
        board_display = self.format_board_for_llm(board)
        
        system_prompt = """You are an expert Minesweeper player. You'll be playing a 9x9 grid with 10 hidden mines.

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

Please analyze the board and provide your reasoning, then make your move.

Your response should have this format:
REASONING: [Explain your analysis of the current board state and strategy]
MOVE: [Either "open <row>,<col>", "flag <row>,<col>", or "unflag <row>,<col>"]

Examples:
REASONING: I can see a 1 at position (2,3) with only one unrevealed neighbor at (1,3), so that must be a mine. I should flag it.
MOVE: flag 1,3

REASONING: I previously flagged (4,5) but now I see it's actually safe based on new information. I should unflag it.
MOVE: unflag 4,5

Choose coordinates from 0-8 for both row and column."""

        # Build conversation messages
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        for entry in self.conversation_history:
            messages.append(entry)
        
        # Add current board state
        if self.move_count == 0:
            current_prompt = f"""Here's the initial board state. Let's start playing!

Current board:
{board_display}

What's your first move?"""
        else:
            current_prompt = f"""Current board state after move #{self.move_count}:
{board_display}

What's your next move?"""
        
        messages.append({"role": "user", "content": current_prompt})

        try:
            print(f"DEBUG: Calling LLM with model: {self.model_name}")
            print(f"DEBUG: Conversation length: {len(messages)} messages")
            
            response = completion(
                model=self.model_name,
                messages=messages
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
            
            # Parse the response to extract reasoning and move
            response_text = content.strip()
            print(f"\n🤖 LLM Response:")
            print("-" * 50)
            print(response_text)
            print("-" * 50)
            
            # Extract move from response
            move = self.extract_move_from_response(response_text)
            
            # Add to conversation history
            self.conversation_history.append({"role": "user", "content": current_prompt})
            self.conversation_history.append({"role": "assistant", "content": response_text})
            
            # Keep conversation history manageable (last 10 exchanges)
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]
            
            return move
            
        except Exception as e:
            print(f"Error getting LLM response: {e}")
            print(f"DEBUG: Exception type: {type(e)}")
            
            # Check for common API errors that might be retryable
            error_str = str(e).lower()
            if any(keyword in error_str for keyword in ['rate limit', 'timeout', 'connection', 'network', 'temporary']):
                print("This appears to be a temporary/network issue that may resolve with retry.")
            elif any(keyword in error_str for keyword in ['api key', 'authentication', 'unauthorized', 'invalid model']):
                print("This appears to be a configuration issue that won't resolve with retry.")
            
            import traceback
            print(f"DEBUG: Full traceback:")
            traceback.print_exc()
            return None
    
    def extract_move_from_response(self, response_text):
        """Extract move command from LLM response"""
        lines = response_text.split('\n')
        
        # Look for MOVE: line
        for line in lines:
            line = line.strip()
            if line.lower().startswith('move:'):
                move = line[5:].strip().lower()
                print(f"Extracted move: {move}")
                return move
        
        # Fallback: look for open/flag commands anywhere in response
        response_lower = response_text.lower()
        import re
        
        # Look for "open X,Y", "flag X,Y", or "unflag X,Y" patterns
        open_match = re.search(r'open\s+(\d),(\d)', response_lower)
        if open_match:
            move = f"open {open_match.group(1)},{open_match.group(2)}"
            print(f"Found open command: {move}")
            return move
            
        flag_match = re.search(r'flag\s+(\d),(\d)', response_lower)
        if flag_match:
            move = f"flag {flag_match.group(1)},{flag_match.group(2)}"
            print(f"Found flag command: {move}")
            return move
            
        unflag_match = re.search(r'unflag\s+(\d),(\d)', response_lower)
        if unflag_match:
            move = f"unflag {unflag_match.group(1)},{unflag_match.group(2)}"
            print(f"Found unflag command: {move}")
            return move
        
        print("Could not extract move from response")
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
        elif move_str.startswith("unflag "):
            coord_str = move_str[7:]
            coords = self.parse_coordinates(coord_str)
            if coords:
                return "unflag", coords
        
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
            print("Current board (compact view):")
            print(self.format_board_compact(board))
            print("\nDetailed board:")
            print(self.format_board_for_llm(board))
            
            if game_over:
                if won:
                    print("*** LLM WON THE GAME! ***")
                else:
                    print("*** LLM hit a mine and lost! ***")
                break
            
            # Get move from LLM with retry logic
            move_str = None
            max_retries = 10
            retry_delay = 50  # seconds
            
            for attempt in range(max_retries):
                if attempt > 0:
                    print(f"\n🔄 Retry attempt {attempt + 1}/{max_retries}")
                
                move_str = self.get_llm_move(board, response)
                if move_str:
                    if attempt > 0:
                        print(f"✅ LLM call succeeded on attempt {attempt + 1}")
                    break
                
                if attempt < max_retries - 1:
                    print(f"❌ LLM call failed (attempt {attempt + 1}/{max_retries})")
                    print(f"⏳ Waiting {retry_delay} seconds before retry...")
                    time.sleep(retry_delay)
                else:
                    print(f"❌ LLM call failed after {max_retries} attempts. Ending game.")
                    print("💡 Check your API keys, model name, and network connection.")
                    return
            
            # Parse and validate move with retry for invalid moves
            action, coords = None, None
            move_attempts = 0
            max_move_attempts = 20
            
            while move_attempts < max_move_attempts:
                action, coords = self.parse_move(move_str)
                
                if not action or not coords:
                    move_attempts += 1
                    print(f"❌ Invalid move format: '{move_str}'")
                    
                    if move_attempts < max_move_attempts:
                        print(f"🔄 Asking LLM to correct the move (attempt {move_attempts + 1}/{max_move_attempts})")
                        
                        # Add error feedback to conversation history
                        error_feedback = f"Your last move '{move_str}' was invalid. Please provide a valid move in the format 'MOVE: open <row>,<col>' or 'MOVE: flag <row>,<col>' or 'MOVE: unflag <row>,<col>' where row and col are numbers from 0-8."
                        self.conversation_history.append({"role": "user", "content": error_feedback})
                        
                        # Get corrected move
                        move_str = self.get_llm_move(board, response)
                        if not move_str:
                            print("❌ LLM failed to provide corrected move")
                            break
                    else:
                        print(f"❌ LLM provided invalid moves {max_move_attempts} times. Ending game.")
                        return
                else:
                    if move_attempts > 0:
                        print(f"✅ LLM provided valid move after correction")
                    break
            
            row, col = coords
            print(f"Executing: {action} at ({row},{col})")
            
            # Send move to server and handle server rejections
            server_attempts = 0
            max_server_attempts = 3
            
            while server_attempts < max_server_attempts:
                response = self.send_request({"action": action, "row": row, "col": col})
                if not response:
                    print("Failed to communicate with server")
                    return
                
                if response.get("success", False):
                    if server_attempts > 0:
                        print(f"✅ Move accepted after correction")
                    break
                else:
                    server_attempts += 1
                    error_msg = response.get('message', 'Unknown error')
                    print(f"❌ Server rejected move: {error_msg}")
                    
                    if server_attempts < max_server_attempts:
                        print(f"🔄 Asking LLM to try a different move (attempt {server_attempts + 1}/{max_server_attempts})")
                        
                        # Add server rejection feedback to conversation
                        rejection_feedback = f"The server rejected your move '{action} {row},{col}' with error: {error_msg}. Please choose a different valid move."
                        self.conversation_history.append({"role": "user", "content": rejection_feedback})
                        
                        # Get new move
                        move_str = self.get_llm_move(board, response)
                        if not move_str:
                            print("❌ LLM failed to provide alternative move")
                            return
                        
                        action, coords = self.parse_move(move_str)
                        if not action or not coords:
                            print(f"❌ LLM provided invalid format again: {move_str}")
                            continue
                        
                        row, col = coords
                        print(f"Trying alternative move: {action} at ({row},{col})")
                    else:
                        print(f"❌ Server rejected {max_server_attempts} moves. Ending game.")
                        return
            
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
