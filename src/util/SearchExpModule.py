from datetime import datetime, timedelta
from typing import Any, Sequence, Type, Sequence, Iterable, Tuple, List, Union, Set
import yaml
from util.FuzzyMatchModule import FuzzyMatch
from enum import Enum
from dds_utils import skipSpaces
import logging


class SearchExp(object):
    """
    Object to contain a search expression. Does not have to be complete/valid.
    Search Term is an enum of keywords/values
    """

    # Illegal WIN filename chars, < > : " / \ | ? *

    classLogger = logging.getLogger('SearchExp')

    class Term(object):
        "Enum like class"

        def __init__(self, term:str, leftExp=None):
            self.term:str = term 
            self.leftExp:SearchExp = leftExp
            self.rightExp:SearchExp = None

        @property
        def valid(self):
            return self.leftExp and self.leftExp.valid and self.rightExp and self.rightExp.valid

        class SearchObject(object):
            "Case-insentive enum for "
            Comic = 'comic'
            Volume = 'volume'
            Shelf = 'shelf'

        class Operator(object):
            "Operators to compare values"

            # General comparisons
            Equals = '='
            EqualsShortcut = ':'
            Approx = '~' # NOTE: I shortened these so its redundant now
            NotEquals = '!='

            # Numeric comparisons
            GreaterThan = '>'
            GreaterEquals = '>='
            LessThan = '<'
            LessEquals = '<='
            
            # Sequence 
            Has = '#'
            NotHas = '^'
            HasEquals = '#='

            # TODO: Since I never want to do pure list comparisons
            # Should do a #= that does a set compare
            
            # SearchExp comparisons
            And = '&'
            Or = '|'
            
            # Shortcut* stuff
            # ApproxShortcut = '~'
            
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
        Needs to permit for an empty object creation
        """

        self.obj:str = None         # str of comic/volume/etc
        self.prop:str = None        # Needs to be string for getattr
        self.compareOp:str = None   # Could be 
        self.value:str = None       # String representation of Python object

        if search_str:
            searchExps, typeHint = SearchExp.parseSearchString(search_str)
            self.obj = searchExps[0].obj
            self.prop = searchExps[0].prop
            self.compareOp = searchExps[0].compareOp
            self.value = searchExps[0].value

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

    def IsNonStrIterable(value:Any) -> Type:
        return not isinstance(value, str) and isinstance(value, Iterable)

    def parseYAMLValue(value:str) -> Any:
        "Parse a value to Python object"
        return yaml.load(value, Loader=yaml.SafeLoader)


    def EvalSearchExp(compValue:Any, searchCompOp:"SearchExp.Term.Operator", searchValue:Any, skipYAMLParse:bool=False) -> bool:
        "Compare values using valid operators"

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

        evalValue:Any = searchValue # Parse Python value from string
        if not skipYAMLParse:
            try:
                evalValue:Any = SearchExp.parseYAMLValue(searchValue)
            except:
                SearchExp.classLogger.warning("Failed to parse query value")
                return False

        evalIsList:bool = SearchExp.IsNonStrIterable(evalValue)
        evalType:Type = SearchExp.DetermineVariableType(evalValue)

        # Cannot do seq has/not_has has if neither val is a sequence
        if searchCompOp in SearchExp.Term.Operator.SEQUENCE_COMPARISON and \
            (not compIsList and not evalIsList):
            raise ValueError(f"For the comparison {searchCompOp}, the either {evalValue} or {compValue} is not a sequence.")
        
        # If [...] = N (number), return len([..]) = N
        if compIsList and evalType in SearchExp.NUMERIC_TYPES and searchCompOp in SearchExp.Term.Operator.EQUAL_ALL:
            return SearchExp.CompareValue(SearchExp.Term.Operator.Equals, len(compValue), evalValue)

        # If types do not match, return False
        if SearchExp.EMPTY_ITERABLE not in [evalType, compType] and \
            evalType != compType and \
            (compType not in [int, float] or evalType not in [int, float]):
            return False
        

        # NOTE: Types are the same, comparison operator is valid
        # Depending on sequences, convert some operators to work better
        
        # ------------ Evaluate the expression ------------

        if not compIsList and not evalIsList: # Both non-sequence
            return SearchExp.CompareValue(searchCompOp, compValue, evalValue)

        elif compIsList and not evalIsList:
            if searchCompOp in SearchExp.Term.Operator.EQUAL_ALL:
                return SearchExp.CompareValue(SearchExp.Term.Operator.Has, compValue, evalValue)
            elif searchCompOp == SearchExp.Term.Operator.NotEquals:
                return SearchExp.CompareValue(SearchExp.Term.Operator.NotHas, compValue, evalValue)
            
            elif searchCompOp in SearchExp.Term.Operator.NUMERIC_COMPARISON:
                return SearchExp.SeqCompareValue(compValue, evalValue, searchCompOp)
                
            elif searchCompOp == SearchExp.Term.Operator.Has:
                return SearchExp.SeqCompareValue(compValue, evalValue)
            elif searchCompOp == SearchExp.Term.Operator.NotHas:
                return not SearchExp.SeqCompareValue(compValue, evalValue)

            raise NotImplemented("This operation is not handled by the eval")
            
        
        elif not compIsList and evalIsList:
            # Swap check of equals all
            if searchCompOp in SearchExp.Term.Operator.EQUAL_ALL:
                return SearchExp.CompareValue(SearchExp.Term.Operator.Has, evalValue, compValue)
            elif searchCompOp in SearchExp.Term.Operator.NotEquals:
                return SearchExp.CompareValue(SearchExp.Term.Operator.NotHas, evalValue, compValue)

            elif searchCompOp in SearchExp.Term.Operator.NUMERIC_COMPARISON:
                raise ValueError(f"Cannot use numeric op {searchCompOp} on Type op Sequence")
        
        elif evalIsList and compIsList:
            if searchCompOp in SearchExp.Term.Operator.EQUAL_ALL or \
                searchCompOp in SearchExp.Term.Operator.NotEquals:
                return SearchExp.CompareValue(searchCompOp, evalValue, compValue)
            
            elif searchCompOp == SearchExp.Term.Operator.HasEquals:
                return SearchExp.SeqSetContains(compValue, evalValue)
            else:
                raise ValueError(f"Cannot make a comparison check for 2 sequences of the operator {searchCompOp}")

    def SeqCompareValue(leftSeq:Any, rightVal:Any, compOp:Term.Operator=Term.Operator.Equals) -> bool:
        "Check through sequence and determine if rightVal is within sequence"

        # NOTE: Only equals/not equals/approx comparisons
        for leftVal in leftSeq:
            if SearchExp.CompareValue(compOp, leftVal, rightVal):
                return True
        return False
    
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

    # See implementation notes for full details
    def parseSearchString(search_string:str) -> Tuple[Tuple["SearchExp"], List[List[Union[int,int]]]]:
        """
        Search String parser, returns a Tuple of SearchExpressions
        Also returns a type-hint so the string can be styled
        """
        # Oh look, another parser
        # TODO: Brackets, Double Quotes, edge cases are not supported
        # Search string returns best match and will ignore failures

        if len(search_string) == 0:
            return [], []
        
        readMode = SearchExp.ReadMode.Pre_Prop # start looking for a prop
        EOL = '\v' #vertical tab is EOL
        search_string += EOL

        track_pt = 0 # Start of word pointer
        lt_pt = skipSpaces(search_string, 0) # End word pointer; Skip leading spaces
        deferLetterMovement = False # switch to new readMode without advancing lt pointer

        string_len = len(search_string)
        spaceOffset = 0 # keep track of trailing spaces

        retVal:List[SearchExp] = [] # NOTE: SearchExp include Op
        typeHint:List[Tuple[int,int]] = [] # NOTE: Only parsed values

        def changeMode(rm:SearchExp.ReadMode):
            nonlocal readMode, deferLetterMovement, spaceOffset, track_pt, lt_pt
            readMode = rm
            deferLetterMovement = True
            # spaceOffset = 0
            track_pt = lt_pt

        while (lt_pt < string_len):
            s_lt = search_string[lt_pt] if lt_pt < string_len else EOL
            # NOTE: Python treats 0 as falsy
            # lastLetterBuffer = 1 if lt_pt == (string_len-1) else 0
            
            str_end = lt_pt  - spaceOffset
            op_end = lt_pt
            # op= lt_pt or lt_pt+buffer (lt is always excluded)
            # non-char= lt_pt-space or lt_pt-space+buffer

            if readMode in [SearchExp.ReadMode.Pre_Prop, SearchExp.ReadMode.Pre_Value]: # Looking for prop or value
                
                if s_lt in SearchExp.Term.Operator.COMPARISON:
                    if len(retVal) > 1 and isinstance(retVal[-2], SearchExp.Term):
                        retVal[-2].rightExp = retVal[-1]
                    retVal.append(SearchExp())
                    changeMode(SearchExp.ReadMode.Comparison)
                
                elif s_lt in SearchExp.Term.Operator.LOGICAL:
                    changeMode(SearchExp.ReadMode.Logical)

                elif s_lt != SearchExp.Term.Space: # word found
                    nextStringReadMode = SearchExp.ReadMode.Prop if readMode == SearchExp.ReadMode.Pre_Prop else SearchExp.ReadMode.Value
                    if readMode == SearchExp.ReadMode.Pre_Prop:
                        if len(retVal) > 1 and isinstance(retVal[-2], SearchExp.Term):
                            retVal[-2].rightExp = retVal[-1]
                        retVal.append(SearchExp())
                    changeMode(nextStringReadMode)


            elif readMode == SearchExp.ReadMode.Prop: # Object+Property
                if s_lt == SearchExp.Term.Period: # Get obj
                    # TODO: Use searchObj enum
                    if lt_pt-track_pt > 0: # only add if object str > 0
                        retVal[-1].obj = search_string[track_pt:str_end] # exclude period
                        typeHint.append([track_pt, str_end])
                    track_pt = skipSpaces(search_string, lt_pt+1) # no defer flag and skip period char

                elif s_lt==EOL or s_lt in SearchExp.Term.Operator.COMPARISON:
                    retVal[-1].prop = search_string[track_pt:str_end]
                    typeHint.append([track_pt, str_end])
                    changeMode(SearchExp.ReadMode.Comparison)
            
            elif readMode == SearchExp.ReadMode.Comparison: # Comparison operator
                if s_lt==EOL or s_lt not in SearchExp.Term.Operator.COMPARISON:
                    searchComp = search_string[track_pt:op_end] # TODO: Use Enum or class?
                    retVal[-1].compareOp = searchComp
                    typeHint.append([track_pt, op_end])
                    lt_pt = skipSpaces(search_string, lt_pt)
                    changeMode(SearchExp.ReadMode.Pre_Value)

            elif readMode == SearchExp.ReadMode.Value: # Value 
                if s_lt==EOL or s_lt in SearchExp.Term.Operator.LOGICAL:
                    retVal[-1].value = search_string[track_pt:str_end]
                    typeHint.append([track_pt, str_end])
                    changeMode(SearchExp.ReadMode.Logical)

            elif readMode == SearchExp.ReadMode.Logical: # Logical operator
                if s_lt==EOL or s_lt not in SearchExp.Term.Operator.LOGICAL:
                    searchOp = search_string[track_pt:op_end]
                    
                    leftVal = retVal[-1] if len(retVal) > 0 and isinstance(retVal[-1], SearchExp) else None
                    retVal.append(SearchExp.Term(searchOp, leftVal))
                    typeHint.append([track_pt, op_end])

                    lt_pt = skipSpaces(search_string, lt_pt)
                    changeMode(SearchExp.ReadMode.Pre_Prop)

            if s_lt == SearchExp.Term.Space:
                spaceOffset += 1
            else:
                spaceOffset = 0

            if s_lt==EOL:
                break # defer logic will cause infinite loop otherwise
                    
            if deferLetterMovement:
                deferLetterMovement = False
            else:
                lt_pt += 1 # Advance

        return retVal, typeHint