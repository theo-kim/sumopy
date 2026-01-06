import re
from collections import deque

class KifParser:
    @staticmethod
    def parse(text):
        """
        Main entry point. Converts raw KIF text into a list of Abstract Syntax Trees (ASTs).
        """
        # First tokenize the files
        tokens = KifParser._tokenize(text)
        # Next build the AST, which is comprised of nested arrays representing parenthetical statements
        ast = KifParser._build_ast(tokens)
        # Next extract all the unique symbols. NOTE that by convention,
        #  labels formatted as "?X" are treated as variables
        # Also note that strings are not treated as labels (either starting with ' or encapsulated with "")
        return ast

    @staticmethod
    def _tokenize(text):
        """
        1. Removes comment lines (starting with ;)
        2. Normalizes whitespace
        3. Splits into a list of tokens
        """
        lines = text.splitlines()
        
        # Filter out lines that start with a semicolon (ignoring leading whitespace)
        # Note: This strictly follows the rule "lines starting with a semicolon"
        active_lines = [line for line in lines if not line.strip().startswith(";")]
        
        # Join back into a single string
        full_text = " ".join(active_lines)
        
        # Add whitespace around parentheses so we can split easily
        # Example: "(a b)" -> " ( a b ) "
        full_text = re.sub(r'\(', ' ( ', full_text)
        full_text = re.sub(r'\)', ' ) ', full_text)
        
        # Split by whitespace to create the token stream
        return full_text.split()

    @staticmethod
    def _build_ast(token_list):
        """
        Parses a list of tokens into a tree structure (nested lists).
        """
        # We use a deque for O(1) pops from the left
        tokens = deque(token_list)
        expressions = []

        while tokens:
            # Check for stray closing parentheses at the top level
            if tokens[0] == ')':
                raise SyntaxError("Unexpected ')' at start of expression")
            
            # Parse one complete S-Expression and add it to our list of expressions
            expressions.append(KifParser._read_from_tokens(tokens))
            
        return expressions

    @staticmethod
    def _read_from_tokens(tokens):
        """
        Recursive function to read a single S-Expression.
        """
        if len(tokens) == 0:
            raise SyntaxError("Unexpected EOF")

        token = tokens.popleft()

        if token == '(':
            # Start of a new list (subtree)
            sub_list = []
            
            # Keep reading until we hit the matching closing parenthesis
            while tokens[0] != ')':
                sub_list.append(KifParser._read_from_tokens(tokens))
            
            tokens.popleft() # Remove the closing ')'
            return sub_list
        
        elif token == ')':
            # This should be handled by the loop in the '(', 
            # so finding one here means unbalanced syntax.
            raise SyntaxError("Unexpected ')'")
        
        else:
            # It's an atom (literal value or identifier)
            return KifParser._atom(token)

    @staticmethod
    def _atom(token):
        """
        Converts tokens to their correct types (int, float, or string).
        """
        try:
            return int(token)
        except ValueError:
            try:
                return float(token)
            except ValueError:
                return token # It's a symbol/string