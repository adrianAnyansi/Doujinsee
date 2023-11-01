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
        """
        Class to hold constants for SearchExp evaluation.
        Designed to be symbols separate from regular strings to make parsing easier and logic clearer

        """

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
            # EqualsShortcut = ':'    # Simple shortcut that's somewhat unnecessary
            Approx = '~'            # NOTE: I shortened these so its redundant now
            NotEquals = '!='        # Negation of list

            # Numeric comparisons
            GreaterThan = '>'
            GreaterEquals = '>='
            LessThan = '<'
            LessEquals = '<='
            
            # Sequence 
            Has = '#'       # Can be individual or subset of list
            NotHas = '!#'    # Opposite of Has
            # Isn't this redundant, I can do list = list for comparison, and list # list for subset
            # HasEquals = '#=' # HasEquals has to be the same list # Isnt this better for 
            
            # OrHas = <# # This could be a shortcut to say: artist is one of these [A,B,C,...]
            # LengthCast = #* # This implicit casts seq & strs to numbers for numeric comparisons
            
            # SearchExp comparisons
            And = '&'       # SearchExp AND SearchExp
            Or = '|'        # SearchExp OR SearchExp

            # Ordering Operators
            # NOTE: Brackets here until I use them
            Bracket_Open = '('  
            Bracket_Close = ')'

            
            # All comparisons
            LOGICAL = set([And, Or])
            
            # Subsets 
            SEQUENCE_COMPARISON = set([Has, NotHas])
            EQUAL_ALL = set([Equals])
            DIRECT_COMPARISON = set([Equals, NotEquals])
            NEAR_DIRECT_COMPARISON = set([Equals, NotEquals, Approx ])
            NUMERIC_COMPARISON = set([GreaterEquals, GreaterThan, LessEquals, LessThan])

            LENGTH_CAST_COMPARISON = set()

            # All comparisons
            COMPARISON = set.union(EQUAL_ALL, NEAR_DIRECT_COMPARISON, NUMERIC_COMPARISON, SEQUENCE_COMPARISON)
            LT_OF_COMPARISON = set(''.join(COMPARISON)) # NOTE: Clunky but single line

            # All the possible operators
            ALL = set.union(COMPARISON, LOGICAL)

        # TODO: Think about how this is handled
        DOUBLE_QUOTE = '"' # TODO: Handle brackets and quotes
        PERIOD = '.'
        SPACE = ' '
        COMMA = ','
        OPEN_SQ_BRACKET = '['
        CLOSE_SQ_BRACKET = ']'
    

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

    
    def preCalcValue(self, force=False) -> Any:
        """Pre-calculate YAML values+types for this value"""
        if force or self.calcValue == None:
            if self.value != None:
                self.calcValue = SearchExp.parseYAMLValue(self.value)
        return self.calcValue
        

    @property
    def valid(self):
        return bool(self.prop) and bool(self.compareOp) and bool(self.value)

    # Class object    
    # TODO: Remove references to this
    attrStrings = ['obj', 'prop', 'compareOp', 'value']

    # @property
    # def attrOrder(self):
    #     return [self.obj, self.prop, self.compareOp, self.value]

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
    SEQ_APPROX = 0.1

    DT_APPROX = timedelta(weeks=1)

    EMPTY_ITERABLE = "EMPTY_ITERABLE"

    class Chain(object):
        """
        This is a Double-Linked-List* of SearchExp <-> logical operator <-> SearchExp ...
        Allows linear parsing of an entire SearchExp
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
            """
            Check if THIS link/chain is valid. Used by isValid chains
            """
            if self.isEmpty():
                return False
            elif self.isSearchExp() and not self.searchExp.valid:
                return False
            elif not self.isSearchExp() and self.logicOp == None:
                return False
            return True
        
        def isValid(self) -> bool:
            "Return True if all links in the chain are valid"
            # TODO: Check operator links, update for brackets 
            currChain = self
            while currChain:
                if not currChain.isSingleLinkValid():
                    return False
                currChain = currChain.next
            return True
        
        def isPartiallyValid(self) -> bool:
            "Return True if Chain contains at least 1 valid SearchExp"
            currChain = self
            while currChain:
                if currChain.isSearchExp() and currChain.searchExp.valid:
                    return True
                currChain = currChain.next
            return False
        
        def getMostValidChain(self) -> "SearchExp.Chain":
            """
            Return the most valid SearchExp Chain from current evaluated SearchExp
            This can be itself if the whole chain is valid
            """
            # TODO: Update when brackets & etc are introduced
            searchExpMode:bool = True
            currChain:SearchExp.Chain = self
            finalChain:SearchExp.Chain = None

            if currChain.isSearchExp() and searchExpMode:
                if finalChain:
                    finalChain.link(currChain)
                    finalChain = currChain

    class TextFormat(object):
        """
        Coloring scheme for different parts of SearchExps
        """
        OBJ             = makeTextCharFormat(QColor("darkorange"), None)
        PROP            = makeTextCharFormat(QColor("Orange"), None)
        VALUE           = makeTextCharFormat(QColor("DarkTurquoise"), None)
        COMPAREOP       = makeTextCharFormat(QColor("LightBlue"), None)
        OPERATOR        = makeTextCharFormat(QColor("White"), None)
        KeyError        = makeTextCharFormat(QColor("DarkRed"), None)

    class ValueType(object):
        # TODO: Turn into a Enum
        NUMBER = 'CMPOBJ_NUMBER'
        ABSTRACT_DATE = 'CMPOBJ_ABSTRACT_DATE'
        STRING = 'CMPOBJ_STRING'
        SEQUENCE = 'CMPOBJ_SEQUENCE'
        EMPTY_SEQ = 'CMPOBJ_EMPTY_SEQUENCE'

    class CmpObj(object):

        def __init__(self, val, forceType=None) -> None:
            self.valType = forceType # Type of the value
            # True if sequence (list, tuple, set, etc) but NOT str
            self.isSeq = isinstance(val, Sequence) and not isinstance(val, str) # True if value is a list or set but not a string
            self.isEmptySeq = None # True if value is an empty List or Set (but not empty str)
            self.val = val

            if self.isSeq:
                self.isEmptySeq = len(val) == 0
                if self.isEmptySeq:
                    self.valType = SearchExp.ValueType.EMPTY_SEQ
                elif forceType == None:
                    self.castType(type(val[0]))
            else:
                self.castType(type(val))


        def castType(self, pythonType):
            if pythonType == str:
                self.valType = SearchExp.ValueType.STRING
            elif pythonType in [int, float]:
                self.valType = SearchExp.ValueType.NUMBER
            # TODO: Abstract Date

        def convertToLowerIfNecessary(self) -> bool:
            "Convert string values to lower for comparisons"
            if self.valType == SearchExp.ValueType.STRING:
                if self.isSeq:
                    self.val = [str_val.lower() for str_val in self.val]
                else:
                    self.val = self.val.lower()
                return True
            return False

        def convertToSetIfNecessary(self) -> bool:
            "Convert sequences to set if necessary"
            # TODO: Certain comparisons could be faster without set conversion
            if self.isSeq:
                self.val = set(self.val)
                return True
            return False
        
        def normalize(self) -> None:
            self.convertToLowerIfNecessary()
            self.convertToSetIfNecessary()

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
        # TODO: Writing a subset of YAML will make parsing much faster
        # However that might be days, and then I have to test it against YAML and it might be slow
        return yaml.load(value, Loader=yaml.SafeLoader)
        # try:
        #     # unsafe YAML parse
        # except:
        #     SearchExp.classLogger.warning(f"Failed to parse YAML value {value}")
        #     return None
        
    NUMERIC_CHAR = set('1234567890.')
    DATESTR_CHAR = set('1234567890-') # 12-04-23
    STR_NUM_MAPPING = {str(digit):digit for digit in range(0,10)}

    @staticmethod
    def castSingleDigit(lt):
        return SearchExp.STR_NUM_MAPPING[lt]

    @staticmethod
    def parseUserValue(value:str) -> Any:
        """
        NOTE: This parser is currently shelved
        Since SE values gets evaluated once, its overkill

        Parse user-input to either
        Sequence of [str, int, float, a_dt]
        str
        int, float,
        a_date or r_date (actually delate this parser)

        NOTE: "" can be expected, spaces should be trimmed
        If differing types are found, values will be cast to str
        """

        if value == None:
            return None
        elif value == '':
            return ''
        
        DBL_QUOTE_flag:bool = False
        SEQ_flag:bool = False
        
        numValue:int = None
        isNumeric:bool = True
        # isDateStr:bool = True
        # period_loc:int = None
        fraction_loc:int = None # TODO: Don't do division until the return value

        retVal:List[str] = []
        st_pt:int = 0
        lt_pt:int = 0

        # TODO: I can also return the types for CmpObj from evaluation

        # TODO: Incremental creation for a_date is necessary since the evaluation can be checked early
        
        def addEvalValue(st_pt, ls_pt):
            nonlocal isNumeric, fraction_loc, numValue
            currStr = value[st_pt:ls_pt]
            if currStr == '': return

            if isNumeric:
                if fraction_loc != None:
                    numValue /= (10 ** fraction_loc)
                retVal.append(numValue)
            # elif isDateStr:
            #     retVal.append(currStr) # TODO: Datestr object creation
            else:
                # remove leading quotes
                currStr = currStr.strip()
                retVal.append(currStr.strip(SearchExp.Term.DOUBLE_QUOTE))

            # Reset parser values
            isNumeric = True
            numValue = None
            fraction_loc = None
        
        while (lt_pt < len(value)):
            curr_lt = value[lt_pt]
            if curr_lt == SearchExp.Term.DOUBLE_QUOTE:
                DBL_QUOTE_flag = not DBL_QUOTE_flag
                isNumeric = False
                # TODO: Need to think about this

            elif DBL_QUOTE_flag:
                pass # ignore all processing 

            elif curr_lt == SearchExp.Term.SPACE and st_pt == lt_pt:
                st_pt += 1  # skip leading spaces

            elif curr_lt == SearchExp.Term.OPEN_SQ_BRACKET:
                SEQ_flag = True
                st_pt = lt_pt+1

            elif SEQ_flag and curr_lt == SearchExp.Term.CLOSE_SQ_BRACKET:
                # SEQ_flag = False # TODO: Should be end of string
                addEvalValue(st_pt, lt_pt)
                st_pt = lt_pt+1 # skip ]

            elif SEQ_flag and curr_lt == SearchExp.Term.COMMA:
                addEvalValue(st_pt, lt_pt)
                st_pt = lt_pt+1 # skip ,

            # TODO: If numValue & trailing spaces, skip numeric process & set flag
            #       then if flag hit in numeric, quit and set numeric = False
            else: # Numeric Process
                isNumeric &= curr_lt in SearchExp.NUMERIC_CHAR

                if (curr_lt == SearchExp.Term.PERIOD):
                    if fraction_loc != None:
                        isNumeric = False
                    fraction_loc = 0
                
                if isNumeric and curr_lt != SearchExp.Term.PERIOD:
                    numValue = 0 if numValue == None else numValue
                    numValue = numValue * 10 + SearchExp.castSingleDigit(curr_lt)
                    if fraction_loc != None:
                        fraction_loc += 1

            lt_pt += 1
        
        addEvalValue(st_pt, lt_pt) # Add final value
        
        # Check if a sequence was found
        if len(retVal) == 1 and not SEQ_flag:
            return retVal[0]
        else:
            return retVal

        # while seqWhileCheck(value[lt_pt]) and dblQuoteWhileCheck(value[lt_pt]):
        #     curr_lt = value[lt_pt]
        #     if curr_lt == SearchExp.Term.OPEN_SQ_BRACKET:
                # recurse
                
            # Check if the letter is valid type

    # =======================================
    # Eval methods
    # =======================================
    
    @staticmethod
    def Eval(compValues:List[Any], searchExpChain:"SearchExp.Chain", discardInvalid:bool=False) -> bool:
        """
        Evaluate an entire SearchExp Chain comparing each value from a stack
        Returns bool if the SearchExpChain matches all values.
        Fails fast with AND logic operators. Succeeds fast with OR logic.
        NOTE: Parser doesn't handle brackets or NOT

        compValues is a List of values to compare vs each SearchExp in the chain
        searchExpChain is the chain to eval
        discardInvalid: If true, invalid SearchExp & operators are ignored during evaluation, allowing for partial matches
        """

        evalBuffer:List[bool] = []
        compareValueCopy:List[Any] = compValues.copy() # shallow copy
        logicOp:SearchExp.Term.Operator = None
        currChain:SearchExp.Chain = searchExpChain

        while currChain:
            if currChain.isSearchExp():
                if currChain.isSingleLinkValid():
                    currChain.searchExp.preCalcValue()
                    evalBuffer.append(SearchExp.EvalSearchExp2(compareValueCopy.pop(0), currChain.searchExp))
                elif not discardInvalid:
                    evalBuffer.append(False)
                else:
                    logicOp = None # Pop logicOp, treat first as empty
            else:
                # TODO: Check logicOp is empty before overwrite
                logicOp = currChain.logicOp
                compareValueCopy.pop(0)
                # NOTE: If brackets are added, simply recurse when bracket found and return answer

                if logicOp == SearchExp.Term.Operator.Or and evalBuffer[-1] == True or \
                    logicOp == SearchExp.Term.Operator.And and evalBuffer[-1] == False:
                    # Shortcut, skip the next searchExp 
                    logicOp = None
                    if currChain.next.isSearchExp():
                        currChain = currChain.next
                        if currChain: 
                            currChain = currChain.next # Skip to next chain
                        continue
            
            # Evaluate Logic OP, VAL1 OP VAL2 and reduce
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
            
        # Finished evaluating
        if len(evalBuffer) == 1:
            return evalBuffer[-1]
        else:
            raise Exception(f"Failed to parse SearchExp.Chain, final buffer{evalBuffer}")

    @staticmethod
    def EvalSearchExp(compValue:Any, searchExp:"SearchExp") -> bool:
        """
        Deprecated; This uses the older eval system & old comparison functions

        Compares external value to a SearchExp using it's own value
        
        Performs many operations to determine type & valid comparisons
        compValue == None (null) will return False
        Invalid comparisons will return False
        See Implement Notes for more details.
        """

        searchCompOp:"SearchExp.Term.Operator" = searchExp.compareOp

        if compValue == None: # NOTE: Having None (YAML null) = never matches
            return False

        compIsList:bool = SearchExp.IsNonStrIterable(compValue)
        compType:Type = SearchExp.DetermineVariableType(compValue)

        if searchCompOp in SearchExp.Term.Operator.NUMERIC_COMPARISON:
            # TODO: When datetime, dont do this
            if compIsList: # NOTE: Convert into list.length comparsion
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
            
            # elif searchCompOp == SearchExp.Term.Operator.HasEquals:
            #     return SearchExp.SeqSetContains(compValue, searchValue)
            else:
                raise ValueError(f"Cannot make a comparison check for 2 sequences of the operator {searchCompOp}")
            
    @staticmethod
    def EvalSearchExp2(propValue:Any, searchExp:"SearchExp") -> bool:
        """
        Compares external value (propValue) to a SearchExp internal value with its comparison operator

        See Implementation Notes for exact comparisons
        """
        
        searchCompOp:"SearchExp.Term.Operator" = searchExp.compareOp

        propCmpObj:SearchExp.CmpObj = SearchExp.CmpObj(propValue)
        compCmpObj:SearchExp.CmpObj = SearchExp.CmpObj(searchExp.preCalcValue())

        # if propCmpObj.isSeq and not compCmpObj.isSeq and searchCompOp in SearchExp.Term.Operator

        # Take the operator, determine valid comparisons
        if searchCompOp in SearchExp.Term.Operator.DIRECT_COMPARISON:
            # TODO: A_dt needs its own comparison operator
            retVal = SearchExp.EqualsComparisonHandler(propCmpObj, compCmpObj)
            if searchCompOp == SearchExp.Term.Operator.NotEquals:
                retVal = not retVal
            return retVal
        
        elif searchCompOp == SearchExp.Term.Operator.Approx:
            return SearchExp.ApproxComparisonHandler(propCmpObj, compCmpObj)
        
        elif searchCompOp in SearchExp.Term.Operator.NUMERIC_COMPARISON:
            return SearchExp.NumericComparisonHandler(propCmpObj, compCmpObj, searchCompOp)
        
        elif searchCompOp in SearchExp.Term.Operator.SEQUENCE_COMPARISON:
            retVal = SearchExp.SequenceComparisonHandler(propCmpObj, compCmpObj)
            if searchCompOp == SearchExp.Term.Operator.NotHas:
                retVal = not retVal
            return retVal
            

    @staticmethod
    def EqualsComparisonHandler(lCmpObj:"SearchExp.CmpObj", rCmpObj:"SearchExp.CmpObj"):
        """
        Handle left == right comparisons
        """
        
        if lCmpObj.valType == rCmpObj.valType: # Valid comparison
            # If string turn to lower, if seq, turn to set
            if lCmpObj.valType == SearchExp.ValueType.STRING or \
            lCmpObj.valType == SearchExp.ValueType.SEQUENCE:
                lCmpObj.normalize()
                rCmpObj.normalize()
            
            return lCmpObj.val == rCmpObj.val
        elif rCmpObj.valType == SearchExp.ValueType.NUMBER:
            if lCmpObj.isSeq: # or lCmpObj.valType == SearchExp.ValueType.STRING:
                return len(lCmpObj.val) == rCmpObj.val
            else:
                return False
        else:
            return False

    @staticmethod
    def ApproxComparisonHandler(propValType:"SearchExp.CmpObj", compValType:"SearchExp.CmpObj"):
        """
        Compares leftVal ~ rightVal.
        This has a complicated resolution
        """

        if propValType.valType != compValType.valType:
            return False
        
        # Compare values with type-specific resolution
        if propValType.valType == SearchExp.ValueType.STRING:
            # TODO: Fuzzy match with a % leftSide match (leven distance maybe?)
            # Shares N amount of letters?
            return SearchExp.StringApproxComparisonHandler(propValType.val, compValType.val)
        
        elif propValType.valType == SearchExp.ValueType.NUMBER:
            high_num = compValType.val * (1+SearchExp.NUMERIC_APPROX)
            low_num = compValType.val * (1-SearchExp.NUMERIC_APPROX)
            return high_num > propValType.val > low_num # this is valid Python btw
        
        # TODO: a_dt comparison
        
        # elif propValType.isEmptySeq:   # TODO: Review
        #     return True
        
        elif propValType.valType == SearchExp.ValueType.SEQUENCE:
            # PropValSeq shares >90% of compValSeq
            propValType.normalize()
            compValType.normalize()
            commonSet = compValType.val & propValType.val # set intersection
            return (len(commonSet)/len(propValType)) > (1-SearchExp.SEQ_APPROX)
        

    @staticmethod
    def StringApproxComparisonHandler(strA:str, strB:str):
        """
        Compares strA ~ strB
        Tries to match 90% of letters in each (after lower())
        """
        a_len = len(strA)
        b_len = len(strB)
        if abs(a_len - b_len) > min(a_len, b_len) * 0.1:
            return False

        lt_hash = {}
        for lt in strA:
            lt_hash.setdefault(lt, 0)
            lt_hash[lt] += 1
        
        # matched_lt_num = 0
        for lt in strB:
            lt_hash.setdefault(lt, 0)
            lt_hash[lt] -= 1 if lt in lt_hash else -1

        matched_lt_num = sum([lt_hash[lt] for lt in lt_hash])
        
        return matched_lt_num < min(a_len, b_len) * (0.1)

    @staticmethod
    def SequenceComparisonHandler(propCmpObj:"SearchExp.CmpObj", compCmpObj:"SearchExp.CmpObj"):
        """
        Compares sequences [...] # [...]
        """
        
        propCmpObj.normalize()
        compCmpObj.normalize()
        
        if not propCmpObj.isSeq and not compCmpObj.isSeq and \
        propCmpObj.valType == SearchExp.ValueType.STRING and \
        compCmpObj.valType == SearchExp.ValueType.STRING:
            return compCmpObj.val in propCmpObj.val # string includes

        elif propCmpObj.isSeq and compCmpObj.isSeq:
            return compCmpObj.val <= propCmpObj.val # set includes (TODO: test performance)
        
        elif propCmpObj.isSeq and not compCmpObj.isSeq:
            return compCmpObj.val in propCmpObj.val
        
        elif compCmpObj.isSeq and not propCmpObj.isSeq:     # Reverse comparison? (might be moved to new op)
            return propCmpObj.val in compCmpObj.val
        
        # TODO: Implement abstract date thingy
        elif propCmpObj.valType in [SearchExp.ValueType.ABSTRACT_DATE]:
            pass

        raise Exception(f'Invalid sequence has comparison')

    @staticmethod
    def NumericComparisonHandler(propCmpObj:"SearchExp.CmpObj", compCmpObj:"SearchExp.CmpObj", numOp:"SearchExp.Term.Operator"):
        """
        Compare propVal * compVal.
        Here * can be >, <, >=, <=
        """

        # Left-hand operand must be a number.
        if compCmpObj.valType != SearchExp.ValueType.NUMBER:
            return False

        # If seq or str, cast to length
        if propCmpObj.isSeq or propCmpObj.valType == SearchExp.ValueType.STRING:
            propCmpObj.val = len(propCmpObj.val)
        elif propCmpObj.valType != SearchExp.ValueType.NUMBER:
            raise Exception(f"Prop value {propCmpObj.val} is not a valid sequence or number")
        
        return SearchExp.NumericEquation(propCmpObj.val, compCmpObj.val, numOp)

    @staticmethod
    def NumericEquation(leftVal, rightVal, numOp):
        "Do left * right & etc"
        if numOp == SearchExp.Term.Operator.GreaterEquals:
            return leftVal >= rightVal
        elif numOp == SearchExp.Term.Operator.GreaterThan:
            return leftVal >  rightVal
        elif numOp == SearchExp.Term.Operator.LessEquals:
            return leftVal <= rightVal
        elif numOp == SearchExp.Term.Operator.LessThan:
            return leftVal <  rightVal
        
        raise Exception(f"Wrong operand sent {numOp}")
    
    @staticmethod
    def TestValueCompare(val1, val2, cmp):
        """
        Test function for quick Python variable comparisons
        """
        # valObj = SearchExp.CmpObj(val1)
        # val2Obj = SearchExp.CmpObj(val2)
        se = SearchExp.ParseText(f'prop {cmp} {val2}')
        return SearchExp.EvalSearchExp2(val1, se.searchExp)
    
    ## --------------------- old comparisons -------------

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
                # NOTE: Deprecated rn
                fuzzyResult:FuzzyMatch.Result = FuzzyMatch.Eval(rightVal, [leftVal])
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
    


    # =============================================
    # Parser
    # =============================================

    class ReadMode(Enum):
        # Unknown = 1
        Comparison = 2
        Prop = 3
        Value = 4
        Logical = 5
        Pre_Prop = 6
        Pre_Value = 7

    @staticmethod
    def ParseText(search_string:str) -> "SearchExp.Chain":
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

            # Looking for prop or value
            if readMode in [SearchExp.ReadMode.Pre_Prop, SearchExp.ReadMode.Pre_Value]: 
                
                if s_lt in SearchExp.Term.Operator.LT_OF_COMPARISON: # Found comparison operator before finding next word
                    if not currChain.isEmpty() and not currChain.isSearchExp(): # Skipping Value|Prop to new SearchExp
                        currChain = currChain.link(SearchExp.Chain(searchExp=SearchExp())) # Create a new chain separating it from operator
                    changeMode(SearchExp.ReadMode.Comparison)
                
                elif s_lt in SearchExp.Term.Operator.LOGICAL: # Change to logical mode, didn't find prop/value
                    changeMode(SearchExp.ReadMode.Logical)

                elif s_lt != SearchExp.Term.SPACE: # word found, change to Prop/Value readMode
                    if readMode == SearchExp.ReadMode.Pre_Prop:
                        if not currChain.isEmpty() and not currChain.isSearchExp(): # separating it from last operator/searchExp
                            currChain = currChain.link(SearchExp.Chain(searchExp=SearchExp()))
                    nextStringReadMode:SearchExp.ReadMode = \
                        SearchExp.ReadMode.Prop if (readMode == SearchExp.ReadMode.Pre_Prop) else SearchExp.ReadMode.Value
                    changeMode(nextStringReadMode)

            # Object + Property retrieval
            elif readMode == SearchExp.ReadMode.Prop: 
                if s_lt == SearchExp.Term.PERIOD: # Get obj
                    if lt_pt-track_pt > 0: # only add if object str > 0
                        currChain.searchExp.obj = search_string[track_pt:str_end] # exclude period
                        if includeTypeHint:
                            typeHint.append([track_pt, str_end])
                    track_pt = skipSpaces(search_string, lt_pt+1) # no defer flag and skip period char
                    # Stay in prop mode until COMPARISON is hit

                elif s_lt==EOL or s_lt in SearchExp.Term.Operator.LT_OF_COMPARISON: # Prop found, save value
                    # FIXME: This logic is bad.
                    # FIXME: This can still fail since ! individually is not valid
                    # So I might add not lol
                    # First its doing a single compare against 2-letter words
                    # 2nd when there are collisions like !() or !\w, it can't backtrack.
                    currChain.searchExp.prop = search_string[track_pt:str_end]
                    if includeTypeHint:
                        typeHint.append([track_pt, str_end])
                    changeMode(SearchExp.ReadMode.Comparison)   # Go to comparison mode
            
            # Get Comparison Operator
            elif readMode == SearchExp.ReadMode.Comparison: 
                if s_lt==EOL or s_lt not in SearchExp.Term.Operator.LT_OF_COMPARISON:
                    compareOp:str = search_string[track_pt:op_end] # TODO: Use Enum or class?
                    currChain.searchExp.compareOp = compareOp

                    if includeTypeHint:
                        typeHint.append([track_pt, op_end])
                    lt_pt = skipSpaces(search_string, lt_pt)
                    changeMode(SearchExp.ReadMode.Pre_Value)

            # Get value
            elif readMode == SearchExp.ReadMode.Value: # Value 
                if s_lt==EOL or s_lt in SearchExp.Term.Operator.LOGICAL:
                    currChain.searchExp.value = search_string[track_pt:str_end]

                    if includeTypeHint:
                        typeHint.append([track_pt, str_end])
                    changeMode(SearchExp.ReadMode.Logical)

            # Logical operator
            elif readMode == SearchExp.ReadMode.Logical: 
                if s_lt==EOL or s_lt not in SearchExp.Term.Operator.LOGICAL:
                    logicOp = search_string[track_pt:op_end]
                    
                    if currChain.isEmpty():
                        currChain.logicOp=logicOp
                    else:
                        currChain = currChain.link(SearchExp.Chain(logicOp=logicOp))
                    
                    if includeTypeHint:
                        typeHint.append([track_pt, op_end])

                    lt_pt = skipSpaces(search_string, lt_pt)
                    changeMode(SearchExp.ReadMode.Pre_Prop)

            if s_lt == SearchExp.Term.SPACE:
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