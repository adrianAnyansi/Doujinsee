from datetime import datetime, timedelta
from typing import Any, Sequence, Type, Sequence, Iterable, Tuple, List, Union, Set
import yaml
from util.FuzzyMatchModule import FuzzyMatch
from enum import Enum
from dds_utils import skipSpaces, makeTextCharFormat
import logging
from PyQt6.QtGui import QColor

class SearchExp(object):
    """
    Object to contain a search expression. Does not have to be complete/valid.
    Search Term is an enum of keywords/values
    """

    # Illegal WIN filename chars, < > : " / \ | ? *

    classLogger = logging.getLogger('SearchExp')

    class Term(object):
        "Enum like class"

        # def __init__(self, term:str, leftExp=None):
        #     self.term:str = term 
        #     self.leftExp:SearchExp = leftExp
        #     self.rightExp:SearchExp = None

        # @property
        # def valid(self):
        #     return self.leftExp and self.leftExp.valid and self.rightExp and self.rightExp.valid

        class SearchObject(object):
            "Case-insentive enum for "
            Comic = 'comic'
            VirtualComic = 'virtualComic'
            AllComics = 'allComic'
            Volume = 'volume'
            Shelf = 'shelf'
            Readable = 'readable' # This is default/None

        class Operator(object):
            "Operators to compare values"

            # General comparisons
            Equals = '='            # For lists, this must be equal
            EqualsShortcut = ':'    # Simple shortcut that's somewhat unnecessary
            Approx = '~'            # NOTE: I shortened these so its redundant now
            NotEquals = '!='        # Negation of list

            # Numeric comparisons
            GreaterThan = '>'
            GreaterEquals = '>='
            LessThan = '<'
            LessEquals = '<='
            
            # Sequence 
            Has = '#'       # Can be individual or subset of list
            NotHas = '^'    # Opposite of Has
            HasEquals = '#=' # HasEquals has to be the same list
            
            # SearchExp comparisons
            And = '&'       # AND 2 searchexp
            Or = '|'        # OR 2 searchexp

            # NOT shouldn't be necessary, but still considering
            # With chain, I can add brackets but that also might be unnecessary/overkill
            
            # All comparisons
            COMPARISON = set([Equals, EqualsShortcut, Approx, GreaterEquals, GreaterThan, LessEquals, LessThan, Has, NotHas])
            LOGICAL = set([And, Or])
            
            # Subsets 
            SEQUENCE_COMPARISON = set([Has, NotHas])
            EQUAL_ALL = set([Equals, EqualsShortcut])
            GENERAL_COMPARISON = set([Equals, EqualsShortcut, Approx, NotEquals])
            NUMERIC_COMPARISON = set([GreaterEquals, GreaterThan, LessEquals, LessThan])

            # All the possible operators
            ALL = set.union(COMPARISON, LOGICAL)

    
        DoubleQuote = '"'
        Period = '.'
        Space = ' '
    

    def __init__(self, search_str:str=None) -> None:
        """
        Init props
        Creates a SearchExp object for comparison
        """

        self.obj:str = None         # str of comic/volume/etc
        self.prop:str = None        # Needs to be string for getattr
        self.compareOp:str = None   # Could be 
        self.value:str = None       # String representation of Python object
        self.calcValue:Any = None

        if search_str:
            searchExpChain, _ = SearchExp.Parse(search_str, includeTypeHint=False)
            # NOTE: Saving the copy by passing by reference just isnt worth it; the state machine is already complicated
            self.obj = searchExpChain[0].searchExp.obj
            self.prop = searchExpChain[0].searchExp.prop
            self.compareOp = searchExpChain[0].searchExp.compareOp
            self.value = searchExpChain[0].searchExp.value

    
    def preCalcValue(self) -> Any:
        """Pre-calculate YAML values+types for this value"""
        if self.calcValue == None:
            self.calcValue = SearchExp.parseYAMLValue(self.value)
        return self.calcValue
        

    @property
    def valid(self):
        return bool(self.prop) and bool(self.compareOp) and bool(self.value)

    # Class object    
    attrStrings = ['obj', 'prop', 'compareOp', 'value']

    @property
    def attrOrder(self):
        return [self.obj, self.prop, self.compareOp, self.value]

    def __repr__(self) -> str:
        if self.obj:
            fullProp = f"{self.obj}.{self.prop}"
        else:
            fullProp = f".{self.prop}"
        return f"{fullProp} {self.compareOp} {self.value}"

    NUMERIC_TYPES = [datetime, float, int]
    NUMERIC_APPROX = 0.1
    NUMERIC_APPROX_LOW = 1-NUMERIC_APPROX
    NUMERIC_APPROX_HIGH = 1+NUMERIC_APPROX

    DT_APPROX = timedelta(weeks=1)

    EMPTY_ITERABLE = "EMPTY_ITERABLE"

    class Chain(object):
        """
        This is a string of valid SearchExp -> logical operator -> SearchExp ...
        Just a helper object to make search parsing easier
        """

        def __init__(self, searchExp:"SearchExp" = None, logicOp:"SearchExp.Term.Operator" = None) -> None:
            "Inits a searchExpChain"

            self.searchExp:SearchExp = searchExp or None 
            # self.calcValue:Any = None

            self.logicOp:SearchExp.Term.Operator = logicOp if not searchExp and logicOp else None

            self.next:"SearchExp.Chain" = None
            self.prev:"SearchExp.Chain" = None # NOTE: Double-linked prob unneeded # NOTE: Actually parser likey

        def isSearchExp(self) -> bool:
            """
            Return True if this SearchExp.Chain is a SearchExp
            """
            return self.searchExp != None and self.logicOp == None
        
        def isEmpty(self) -> bool:
            "Return True if uninitialized"
            return self.searchExp == None and self.logicOp == None

        def link(self, nextChain:"SearchExp.Chain") -> "SearchExp.Chain":
            """
            Link to next pointer.
            Must be the opposite of the current chain type
            """
            # chainOpposite:bool = self.isSearchExp() != nextChain.isSearchExp()
            # if chainOpposite:
            # NOTE: If I support NOT or I support brackets, this can't be true
            self.next = nextChain
            nextChain.prev = self
            
            return nextChain
        
        def preCalcValues(self) -> None:
            """Pre-calculate YAML values+types in the searchExp Chain"""
            currChain = self
            while currChain:
                if currChain.isSearchExp():
                    currChain.searchExp.preCalcValue()
                currChain = currChain.next

        # NOTE: This might be asking for trouble, you shouldn't need to iterate like this to evaluate it
        def __getitem__(self, num:int) -> "SearchExp.Chain":
            "Helper function to access stuff "
            # TODO: Needs to be bounded cause of things
            if num < 0:
                return self._preverseN(num)
            else:
                return self._transverseN(num)
            
        def __bool__(self) -> None:
            return not self.isEmpty()
        
        def __len__(self) -> None:
            raise Exception("Calling length on a linked list")
        
        def _preverseN(self, num:int) -> "SearchExp.Chain":
            "Transverse upwards N times down the linked list"
            currChain = self
            for n in range(num):
                if currChain.prev:
                    currChain = currChain.prev
                else:
                    break
            return currChain
                    
        def _transverseN(self, num:int) -> "SearchExp.Chain":
            "Transverse N times down the linked list"
            currChain = self
            for n in range(num):
                if currChain.next:
                    currChain = currChain.next
                else:
                    break
            return currChain
        
        def nextSearchType(self, searchTypeFlag:bool=True) -> "SearchExp.Chain":
            """
            Return the next searchType Chain
            Changing the searchTypeFlag will get an Operator Chain
            """
            currChain = self.next
            while currChain and (not currChain.isSearchExp() if searchTypeFlag else currChain.isSearchExp()):
                currChain = currChain.next
            return currChain
        
        def isSingleLinkValid(self) -> bool:
            if self.isEmpty():
                return False
            elif self.isSearchExp() and not self.searchExp.valid:
                return False
            elif not self.isSearchExp() and self.logicOp == None:
                return False
            return True
        
        def isValid(self) -> bool:
            "Return True if the chain is valid"
            currChain = self
            while currChain:
                if not currChain.isSingleLinkValid():
                    return False
                currChain = currChain.next
            
            return True

    class TextFormat(object):
        OBJ             = makeTextCharFormat(QColor("darkorange"), None)
        PROP            = makeTextCharFormat(QColor("Orange"), None)
        VALUE           = makeTextCharFormat(QColor("DarkTurquoise"), None)
        COMPAREOP       = makeTextCharFormat(QColor("LightBlue"), None)
        OPERATOR        = makeTextCharFormat(QColor("White"), None)

    @staticmethod
    def DetermineVariableType(compValue:Any) -> Type:
        "Helper function to find a type from arbitary compValue"

        isSeq = isinstance(compValue, Sequence)
        if isSeq:
            if len(compValue) == 0:
                return SearchExp.EMPTY_ITERABLE
            else:
                return type(compValue[0])
        else:
            return type(compValue)

    @staticmethod
    def IsNonStrIterable(value:Any) -> Type:
        return not isinstance(value, str) and isinstance(value, Iterable)

    @staticmethod
    def parseYAMLValue(value:str) -> Any:
        "Parse a SearchExp value to Python object (str, int, float or sequence of the previous)"
        # TODO: Writing a subset of this will make parsing much faster
        return yaml.load(value, Loader=yaml.SafeLoader)
        # try:
        #     # unsafe YAML parse
        # except:
        #     SearchExp.classLogger.warning(f"Failed to parse YAML value {value}")
        #     return None
        
    
    @staticmethod
    def Eval(compValues:List[Any], searchExpChain:"SearchExp.Chain") -> bool:
        """
        Evaluate an entire SearchExp Chain comparing multiple values together.
        Returns bool if the SearchExpChain matches all values.
        Fails fast with AND logic operators.
        NOTE: Parser ignores AND/OR precedence, doesn't handle brackets or NOT
        """

        evalBuffer:List[bool] = []
        compareValueCopy:List[Any] = compValues.copy() # shallow copy
        logicOp:SearchExp.Term.Operator = None
        currChain:SearchExp.Chain = searchExpChain

        while currChain:
            if currChain.isSearchExp():
                currChain.preCalcValues()
                evalBuffer.append(SearchExp.EvalSearchExp(compareValueCopy.pop(0), currChain.searchExp))
            else:
                logicOp = currChain.logicOp
                compareValueCopy.pop(0)
                # NOTE: If brackets are added, simply recurse when bracket found and return answer

                if logicOp == SearchExp.Term.Operator.Or and evalBuffer[-1] == True:
                    # Shortcut, ignore the next searchExp 
                    logicOp = None
                    if currChain.next.isSearchExp():
                        currChain = currChain.next
                        if currChain: 
                            currChain = currChain.next # Skip to next chain
                        continue
                # TODO: Handle NOT here with a flag
            
            # Evaluate the current formula and reduce
            if logicOp and len(evalBuffer) > 1:
                ans:bool = None
                val1:bool = evalBuffer.pop(-1)
                val2:bool = evalBuffer.pop(-1)
                if logicOp == SearchExp.Term.Operator.And:
                    ans = val1 and val2
                elif logicOp == SearchExp.Term.Operator.Or:
                    ans = val1 or val2
                logicOp = None
                evalBuffer.append(ans)
        
            currChain = currChain.next
            
        if len(evalBuffer) == 1:
            return evalBuffer[-1]
        else:
            raise Exception(f"Failed to parse SearchExp.Chain, final buffer{evalBuffer}")



    @staticmethod
    def EvalSearchExp(compValue:Any, searchExp:"SearchExp") -> bool:
        """
        Compare values using valid operators
        If skipYAMLParse is True, then the searchValue is a string that has not been parsed to a Python value
        """

        searchCompOp:"SearchExp.Term.Operator" = searchExp.compareOp

        if compValue == None: # NOTE: Having None (YAML null) = never matches
            return False

        compIsList:bool = SearchExp.IsNonStrIterable(compValue)
        compType:Type = SearchExp.DetermineVariableType(compValue)

        if searchCompOp in SearchExp.Term.Operator.NUMERIC_COMPARISON:
            # TODO: When datetime, dont do this
            if compIsList: # NOTE: Convert into length comparsion
                compValue = len(compValue)
                compIsList = False
                compType = int
            # elif compType == SearchExp.EMPTY_ITERABLE: # Cannot match numeric op, return false
            #     return False
            elif compType not in SearchExp.NUMERIC_TYPES:
                raise ValueError(f"For type {compType}, a numeric comparison {searchCompOp} cannot be used.")

        # evalValue:Any = searchValue # Parse Python value from string
        searchExp.preCalcValue()    # NOTE: Incase it wasn't precalc-ed
        searchValue:Any = searchExp.calcValue

        evalIsList:bool = SearchExp.IsNonStrIterable(searchValue)
        evalType:Type = SearchExp.DetermineVariableType(searchValue)

        # Cannot do seq has/not_has has if neither val is a sequence
        if searchCompOp in SearchExp.Term.Operator.SEQUENCE_COMPARISON and \
            (not compIsList and not evalIsList):
            raise ValueError(f"For the comparison {searchCompOp}, the either {searchValue} or {compValue} is not a sequence.")
        
        # If [...] = N (number), return len([..]) = N
        if compIsList and evalType in SearchExp.NUMERIC_TYPES and searchCompOp in SearchExp.Term.Operator.EQUAL_ALL:
            return SearchExp.CompareValue(SearchExp.Term.Operator.Equals, len(compValue), searchValue)

        # If types do not match, return False
        if SearchExp.EMPTY_ITERABLE not in [evalType, compType] and \
            evalType != compType and \
            (compType not in [int, float] or evalType not in [int, float]):
            return False
        

        # NOTE: Types are the same, comparison operator is valid
        # Depending on sequences, convert some operators to work better
        
        # ------------ Evaluate the expression ------------

        if not compIsList and not evalIsList: # Both non-sequence
            return SearchExp.CompareValue(searchCompOp, compValue, searchValue)

        elif compIsList and not evalIsList:
            if searchCompOp in SearchExp.Term.Operator.EQUAL_ALL:
                return SearchExp.CompareValue(SearchExp.Term.Operator.Has, compValue, searchValue)
            elif searchCompOp == SearchExp.Term.Operator.NotEquals:
                return SearchExp.CompareValue(SearchExp.Term.Operator.NotHas, compValue, searchValue)
            
            elif searchCompOp in SearchExp.Term.Operator.NUMERIC_COMPARISON:
                return SearchExp.SeqCompareValue(compValue, searchValue, searchCompOp)
                
            elif searchCompOp == SearchExp.Term.Operator.Has:
                return SearchExp.SeqCompareValue(compValue, searchValue)
            elif searchCompOp == SearchExp.Term.Operator.NotHas:
                return not SearchExp.SeqCompareValue(compValue, searchValue)

            raise NotImplemented("This operation is not handled by the eval")
            
        
        elif not compIsList and evalIsList:
            # Swap check of equals all
            if searchCompOp in SearchExp.Term.Operator.EQUAL_ALL:
                return SearchExp.CompareValue(SearchExp.Term.Operator.Has, searchValue, compValue)
            elif searchCompOp in SearchExp.Term.Operator.NotEquals:
                return SearchExp.CompareValue(SearchExp.Term.Operator.NotHas, searchValue, compValue)

            elif searchCompOp in SearchExp.Term.Operator.NUMERIC_COMPARISON:
                raise ValueError(f"Cannot use numeric op {searchCompOp} on Type op Sequence")
        
        elif evalIsList and compIsList:
            if searchCompOp in SearchExp.Term.Operator.EQUAL_ALL or \
                searchCompOp in SearchExp.Term.Operator.NotEquals:
                return SearchExp.CompareValue(searchCompOp, searchValue, compValue)
            
            elif searchCompOp == SearchExp.Term.Operator.HasEquals:
                return SearchExp.SeqSetContains(compValue, searchValue)
            else:
                raise ValueError(f"Cannot make a comparison check for 2 sequences of the operator {searchCompOp}")

    @staticmethod
    def SeqCompareValue(leftSeq:Any, rightVal:Any, compOp:Term.Operator=Term.Operator.Equals) -> bool:
        "Check through sequence and determine if rightVal is within sequence"

        # NOTE: Only equals/not equals/approx comparisons
        for leftVal in leftSeq:
            if SearchExp.CompareValue(compOp, leftVal, rightVal):
                return True
        return False
    
    @staticmethod
    def SeqSetContains(leftSeq:Any, rightSeq:Any):
        "Check if rightSeq is a subset of leftSeq"

        def addToSet(S_set:Set, S_seq:Sequence):
            for val in S_seq:
                if isinstance(val, str): S_set.add(val.lower().strip())
                else: S_set.add(val)
            return S_set

        leftSet = addToSet(set(), leftSeq)
        size = len(leftSet)
        leftSet = addToSet(leftSet, rightSeq)

        return size == len(leftSet)
        
    @staticmethod
    def CompareValue(searchCompOp:"SearchExp.Term.Operator", leftVal:Any, rightVal:Any) -> bool:
        """Compare 2 values using an operator. 
        Assumptions is values are type-checked and operating well
        """

        # rightIsList:bool = isinstance(rightVal, list)

        if isinstance(leftVal, str):
            leftVal = leftVal.lower().strip()
        
        if isinstance(rightVal, str):
            rightVal = rightVal.lower().strip()

        
        if searchCompOp in SearchExp.Term.Operator.EQUAL_ALL:
            return leftVal == rightVal
        elif searchCompOp == SearchExp.Term.Operator.NotEquals:
            return leftVal != rightVal
        
        elif searchCompOp == SearchExp.Term.Operator.Approx:
            if isinstance(leftVal, str):
                fuzzyResult:FuzzyMatch.FuzzyResult = FuzzyMatch.fuzzyMatchWordSet(rightVal, leftVal)
                return fuzzyResult.score > 100 # This needs to be tested*
            elif type(leftVal) in [int, float]:
                return leftVal > rightVal*SearchExp.NUMERIC_APPROX_LOW \
                        and leftVal < rightVal*SearchExp.NUMERIC_APPROX_HIGH

            elif type(leftVal) is datetime:
                return leftVal > (rightVal-SearchExp.DT_APPROX) \
                        and leftVal < (rightVal+SearchExp.DT_APPROX)
            
        elif searchCompOp in SearchExp.Term.Operator.NUMERIC_COMPARISON:
            parseString:str = f"{leftVal} {searchCompOp} {rightVal}"
            return eval(parseString, None) # NOTE: has no access to global variables

        elif searchCompOp == SearchExp.Term.Operator.Has:
            return rightVal in leftVal
        elif searchCompOp == SearchExp.Term.Operator.NotHas:
            return rightVal not in leftVal        
    
    class ReadMode(Enum):
        # Unknown = 1
        Comparison = 2
        Prop = 3
        Value = 4
        Logical = 5
        Pre_Prop = 6
        Pre_Value = 7

    @staticmethod
    def ParseText(search_string:str) -> Tuple["SearchExp.Chain"]:
        "Helper function for just SearchChain"
        return SearchExp.Parse(search_string, False)[0]

    # See implementation notes for full details
    @staticmethod
    def Parse(search_string:str, includeTypeHint=False) -> Tuple["SearchExp.Chain", List[Union[int,int]]]:
        """
        Search String parser, returns a Tuple of SearchExpressions
        Also returns a type-hint so the string can be styled
        """
        # Oh look, another parser
        # TODO: Brackets, Double Quotes, edge cases are not supported
        # Search string returns best match and will ignore failures

        if len(search_string) == 0:
            return None, []
        
        readMode = SearchExp.ReadMode.Pre_Prop # start looking for a prop
        EOL = '\v' # vertical tab is declared as EOL to make it easy for parser
        search_string += EOL

        track_pt = 0 # Start of word pointer
        lt_pt = skipSpaces(search_string, 0) # End word pointer; Skip leading spaces
        deferLetterMovement = False # switch to new readMode without advancing lt pointer

        string_len:int = len(search_string)
        spaceOffset:int = 0 # keep track of trailing spaces

        # retVal:List[SearchExp] = [] # NOTE: SearchExp include Op
        currChain:SearchExp.Chain = SearchExp.Chain()
        startChain:SearchExp.Chain = currChain # keep reference
        typeHint:List[Tuple[int,int]] = [] # NOTE: Only parsed values

        def changeMode(rm:SearchExp.ReadMode):
            nonlocal readMode, deferLetterMovement, spaceOffset, track_pt, lt_pt
            readMode = rm

            if currChain.isEmpty() and readMode != SearchExp.ReadMode.Logical: # Create new chain for prop
                currChain.searchExp = SearchExp()

            deferLetterMovement = True
            # spaceOffset = 0
            track_pt = lt_pt

        while (lt_pt < string_len):
            s_lt:str = search_string[lt_pt] if lt_pt < string_len else EOL # current string being parsed
            # NOTE: Python treats 0 as falsy
            
            str_end:str = lt_pt  - spaceOffset  # end of parsed word with trailing spaces removed
            op_end:str = lt_pt                  # end of parsed word
            # op= lt_pt or lt_pt+buffer (lt is always excluded)
            # non-char= lt_pt-space or lt_pt-space+buffer

            if readMode in [SearchExp.ReadMode.Pre_Prop, SearchExp.ReadMode.Pre_Value]: # Looking for prop or value
                
                if s_lt in SearchExp.Term.Operator.COMPARISON: # Found comparison operator before finding next word
                    if not currChain.isEmpty() and not currChain.isSearchExp(): # Skipping Value|Prop to new SearchExp
                        currChain = currChain.link(SearchExp.Chain(searchExp=SearchExp())) # Create a new chain separating it from operator
                    # if len(retVal) > 1 and isinstance(retVal[-2], SearchExp.Term):
                    #     retVal[-2].rightExp = retVal[-1]
                    # retVal.append(SearchExp())
                    changeMode(SearchExp.ReadMode.Comparison)
                
                elif s_lt in SearchExp.Term.Operator.LOGICAL: # Change to logical mode, didn't find prop/value
                    changeMode(SearchExp.ReadMode.Logical)

                elif s_lt != SearchExp.Term.Space: # word found, change to Prop/Value readMode
                    if readMode == SearchExp.ReadMode.Pre_Prop:
                        if not currChain.isEmpty() and not currChain.isSearchExp(): # separating it from last operator/searchExp
                            currChain = currChain.link(SearchExp.Chain(searchExp=SearchExp())) 
                        # if len(retVal) > 1 and isinstance(retVal[-2], SearchExp.Term):
                        #     retVal[-2].rightExp = retVal[-1]
                        # retVal.append(SearchExp())
                    nextStringReadMode:SearchExp.ReadMode = \
                        SearchExp.ReadMode.Prop if readMode == SearchExp.ReadMode.Pre_Prop else SearchExp.ReadMode.Value
                    changeMode(nextStringReadMode)


            elif readMode == SearchExp.ReadMode.Prop: # Object + Property retrieval
                if s_lt == SearchExp.Term.Period: # Get obj
                    if lt_pt-track_pt > 0: # only add if object str > 0
                        currChain.searchExp.obj = search_string[track_pt:str_end] # exclude period
                        # retVal[-1].obj = search_string[track_pt:str_end] # exclude period
                        if includeTypeHint:
                            typeHint.append([track_pt, str_end])
                    track_pt = skipSpaces(search_string, lt_pt+1) # no defer flag and skip period char
                    # Stay in prop mode until COMPARISON is hit

                elif s_lt==EOL or s_lt in SearchExp.Term.Operator.COMPARISON: # Prop found, save value
                    # FIXME: This logic is bad.
                    # First its doing a single compare against 2-letter words
                    # 2nd when there are collisions like !() or !\w, it can't backtrack.
                    currChain.searchExp.prop = search_string[track_pt:str_end]
                    # retVal[-1].prop = search_string[track_pt:str_end]
                    if includeTypeHint:
                        typeHint.append([track_pt, str_end])
                    changeMode(SearchExp.ReadMode.Comparison)   # Go to comparison mode
            
            elif readMode == SearchExp.ReadMode.Comparison: # Comparison mode
                if s_lt==EOL or s_lt not in SearchExp.Term.Operator.COMPARISON:
                    compareOp:str = search_string[track_pt:op_end] # TODO: Use Enum or class?
                    currChain.searchExp.compareOp = compareOp
                    # retVal[-1].compareOp = searchComp
                    if includeTypeHint:
                        typeHint.append([track_pt, op_end])
                    lt_pt = skipSpaces(search_string, lt_pt)
                    changeMode(SearchExp.ReadMode.Pre_Value)

            elif readMode == SearchExp.ReadMode.Value: # Value 
                if s_lt==EOL or s_lt in SearchExp.Term.Operator.LOGICAL:
                    currChain.searchExp.value = search_string[track_pt:str_end]
                    # retVal[-1].value = search_string[track_pt:str_end]
                    if includeTypeHint:
                        typeHint.append([track_pt, str_end])
                    changeMode(SearchExp.ReadMode.Logical)

            elif readMode == SearchExp.ReadMode.Logical: # Logical operator
                if s_lt==EOL or s_lt not in SearchExp.Term.Operator.LOGICAL:
                    logicOp = search_string[track_pt:op_end]
                    
                    # leftVal = retVal[-1] if len(retVal) > 0 and isinstance(retVal[-1], SearchExp) else None
                    # retVal.append(SearchExp.Term(searchOp, leftVal))
                    if currChain.isEmpty():
                        currChain.logicOp=logicOp
                    else:
                        currChain = currChain.link(SearchExp.Chain(logicOp=logicOp))
                    if includeTypeHint:
                        typeHint.append([track_pt, op_end])

                    lt_pt = skipSpaces(search_string, lt_pt)
                    changeMode(SearchExp.ReadMode.Pre_Prop)

            if s_lt == SearchExp.Term.Space:
                spaceOffset += 1
            else:
                spaceOffset = 0

            if s_lt==EOL:
                break # defer logic will cause infinite loop otherwise
                    
            if deferLetterMovement: # Defer movement pointer for 1 frame
                deferLetterMovement = False
            else:
                lt_pt += 1 # Advance

        return startChain, typeHint