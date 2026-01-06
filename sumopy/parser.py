from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re
from collections import deque

AST = list['AST'] | list[str]

SUBCLASS = "subclass"
INSTANCE = "instance"
SUBRELATION = "subrelation"

class SymbolType(Enum) :
    """Keep track of symbol type"""
    CLASS = 1
    FUNCTION = 2
    INSTANCE = 3
    RELATION = 4
    RELATION_OR_FUNCTION = 5
    UNKNOWN = 0

@dataclass
class SymbolDef() :
    """A definition for a s / commentsymbol"""
    name: str
    symbol_type: SymbolType
    definitions: list[AST]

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
        # Next extract all the unique symbols
        symbols = KifParser._extract_symbols(ast)

        # Now that we have the AST and symbols, the next step is to "categorize" symbols
        #  into either A) classes, B) instances, C) functions or D) relations
        KifParser._categorize_symbols(symbols, ast)

        for s in symbols.values() :
            print(f"{s.name} => {s.symbol_type}")

        return ast

    @staticmethod
    def _categorize_symbols(symbols: dict[str, SymbolDef], ast):
        """Determine whether each symbol is a function, class, instance, or relation
        based on the ontology"""
        # iterate through all the symbols to determine their type
        # Do this in two passes, first find the classes and obvious relations
        for sym in symbols.values() :
            if sym.symbol_type != SymbolType.UNKNOWN :
                continue
            for defn in sym.definitions :
                if defn[0] == SUBCLASS :
                    # if the symbol appears in a subclass statement, 
                    #  then it's definately a class
                    if defn[1] == sym.name or defn[2] == sym.name :
                        sym.symbol_type = SymbolType.CLASS
                        break

        # Determine if it's an instance or a relation/function
        #  Things that are instances won't appear as the first 
        #  position in a LISP term
        for sym in symbols.values() :
            # if its already been assigned a type, skip it
            if sym.symbol_type != SymbolType.UNKNOWN :
                continue
            for defn in sym.definitions :
                # for each definition for the symbol, find one that 
                #  is a instance definition and the first arg is the 
                #  symbol in question
                # Only situtations where the symbol is the subject of 
                #  an instance indicates the item is an instance
                if defn[0] == sym.name :
                    # If the symbol is the first part of a clause its
                    #  either a function or relation
                    sym.symbol_type = SymbolType.RELATION_OR_FUNCTION
                    break
            else :
                sym.symbol_type = SymbolType.INSTANCE
        return symbols

    @staticmethod
    def _extract_symbols(ast: AST) -> dict[str, SymbolDef] :
        """
        Extracts all unique symbols from the AST.
        "Symbols" are considered any string that is not already encapsulated in quotes
        (single or double), start with a backtick, or are variables (which start with
        a question mark).
        """
        symbols_map = {}

        def get_symbols(node, collected):
            if isinstance(node, list):
                for item in node:
                    get_symbols(item, collected)
            elif isinstance(node, str):
                # Filter out variables
                if node.startswith('?'):
                    return
                # Filter out literals starting with backtick
                if node.startswith('`'):
                    return
                # Filter out quoted strings (must be at least 2 chars to be encapsulated)
                if len(node) >= 2 and ((node.startswith('"') and node.endswith('"')) or (node.startswith("'") and node.endswith("'"))):
                    return
                collected.add(node)

        for expression in ast:
            found = set()
            get_symbols(expression, found)
            
            for sym in found:
                if sym not in symbols_map:
                    symbols_map[sym] = SymbolDef(name=sym, symbol_type=SymbolType.UNKNOWN, definitions=[])
                symbols_map[sym].definitions.append(expression)

        return symbols_map

    @staticmethod
    def _tokenize(text: str) -> list[str]:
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
        
        # Tokenize using regex to preserve strings with spaces
        # Matches:
        # 1. Double-quoted strings (handling escapes)
        # 2. Single-quoted strings (handling escapes)
        # 3. Parentheses
        # 4. Non-whitespace atoms
        token_pattern = r'"(?:\\.|[^\\"])*"|\'(?:\\.|[^\\\'])*\'|[()]|[^\s()]+'
        return re.findall(token_pattern, full_text)

    @staticmethod
    def _build_ast(token_list: list[str]) -> AST :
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