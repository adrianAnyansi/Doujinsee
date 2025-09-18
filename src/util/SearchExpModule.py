from datetime import datetime, timedelta
from typing import (Any, Optional, Self, Sequence, Type, Sequence, 
                    Iterable, Tuple, List, Union, 
                    Set, Dict, Type, TypeAlias)
import yaml
from util.FuzzyMatchModule import FuzzyMatch
from enum import Enum, StrEnum, nonmember
from dds_utils import skipSpaces, makeTextCharFormat
import logging
from PyQt6.QtGui import QColor
from string import digits as STRING_DIGITS
from string import ascii_letters
# from warnings import deprecated

class SearchExp(object):
    """
    Object to contain a search expression. Does not have to be complete/valid.
    Search Term is an enum of keywords/values.

    A chain is a linked-list of SearchExps that chain together for multiple Searches.
    """

    # Illegal WIN filename chars, < > : " / \ | ? *

    classLogger = logging.getLogger('SearchExp')

    class Term(object):
        """
        Class to hold constants for SearchExp evaluation.
        Designed to be symbols separate from regular strings to make parsing easier and logic clearer

        """

        class SearchObject(StrEnum):
            "Case-insentive enum for Readable properties"
            Comic = 'comic'
            VirtualComic = 'virtualComic'
            AllComics = 'allComic'
            Volume = 'volume'
            Shelf = 'shelf'
            Readable = 'readable' # This is default/None

        class CmpOp(StrEnum):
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
            # Numeric Ranges
            Range = '<>' # Between 2 values in a sequence.
            RangeLE = '<=>' # TODO: Gotta think of a better operator
            RangeGE = '<>='
            RangeLGE = '<=>='
            
            # Sequence 
            Has = '#'       # Can be individual or subset of list
            NotHas = '!#'    # Opposite of Has
            # HasNone = '#*'  # Has none of the items in the list

            # HasEquals = '#=' # HasEquals is replaced by seq = seq
            # OrHas = <# 
                # This could be: prop in [A,B,C,...] -> Now Has (#) handles this oobject
                # Internally the system swaps obj # [] checks to be [] # obj

            # LengthCast = #* 
                # This implicit casts seq & strs to numbers for numeric comparisons
                # Internally seq = num is cast to length check

            # Grouped subsets
            SEQUENCE_COMPARISON = nonmember(set([Has, NotHas]))
            EQUAL_ALL = nonmember(set([Equals]))
            DIRECT_COMPARISON = nonmember(set([Equals, NotEquals]))
            NEAR_DIRECT_COMPARISON = nonmember(set([Equals, NotEquals, Approx ]))
            NUMERIC_COMPARISON = nonmember(set([GreaterEquals, 
                                                GreaterThan, LessEquals, LessThan]))
            
            ALL = nonmember(set.union(EQUAL_ALL, NEAR_DIRECT_COMPARISON, NUMERIC_COMPARISON, SEQUENCE_COMPARISON))
            LT_OF_COMPARISON = nonmember(set(''.join(ALL))) # NOTE: Clunky but single line
            
        class LogicOp(StrEnum):
            "Logic Chaining for SearchExp"
            And = '&'       # SearchExp AND SearchExp
            Or = '|'        # SearchExp OR SearchExp

            ALL = nonmember(set([And, Or]))

        class OtherOp(StrEnum):
            "Ordering Operators"
            # NOTE: Brackets here until I use them
            Bracket_Open = '('  
            Bracket_Close = ')'

            # NOT operator
            # NOTE: Not implemented until Parser rewrite
            # NotBracket = '!('

        # All the possible operators
        ALL_OPS = set.union(CmpOp.ALL, LogicOp.ALL)

        class ParseOp(StrEnum):
            "Symbols used for SearchExp Parsing"
            # TODO: Think about how this is handled
            DOUBLE_QUOTE = '"' # TODO: Handle brackets and quotes
            PERIOD = '.'
            SPACE = ' '
            COMMA = ','
            BACK_SLASH = '/'
            OPEN_SQ_BRACKET = '['
            CLOSE_SQ_BRACKET = ']'

    PropType = float | int | str | datetime

    class PropTypeConstant(object):
        NUMERIC = [datetime, float, int]

        NUMERIC_APPROX = 0.1
        NUMERIC_APPROX_LOW = 1-NUMERIC_APPROX
        NUMERIC_APPROX_HIGH = 1+NUMERIC_APPROX
        SEQ_APPROX = 0.1
        DT_APPROX = timedelta(weeks=1)

        EMPTY_ITERABLE = 'EMPTY_ITERABLE'

    def __init__(self, search_str:str=None) -> None:
        """
        Init props
        Creates a SearchExp object for comparison
        """

        self.obj:str = None         # str of comic/volume/etc, readable type
        self.prop:str = None        # Needs to be string for getattr
        self.compareOp:"SearchExp.Term.CmpOp" = None   # Operator
        self.value:str = None       # String representation of Python object
        self.calcValue:Any = None   # Valid Python valid

        if search_str:
            searchExpChain, _ = SearchExp.Parse(search_str, includeTypeHint=False)
            # NOTE: Saving the copy by passing by reference just isnt worth it; the state machine is already complicated
            self.obj = searchExpChain[0].searchExp.obj
            self.prop = searchExpChain[0].searchExp.prop
            self.compareOp = searchExpChain[0].searchExp.compareOp
            self.value = searchExpChain[0].searchExp.value

    UseYAMLValueParser = True
    
    def preCalcValue(self, force=False) -> Any:
        """Pre-calculate YAML values+types for this value"""
        if force or self.calcValue == None:
            if self.value != None:
                self.calcValue = SearchExp.parseRawValue(self.value)
        return self.calcValue

    @staticmethod
    def parseRawValue(value_str:str) -> Any:
        "Parse raw value to valid Python type"
        if SearchExp.UseYAMLValueParser:
            return SearchExp.Parser.parseWithYAMLParser(value_str)
        else:
            return SearchExp.Parser.parseWUserParser(value_str)

    @property
    def valid(self):
        "Return if this SearchExp is valid"
        return bool(self.prop) and bool(self.compareOp) and bool(self.value)

    def __repr__(self) -> str:
        "Human readable repr of search expression"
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

    EMPTY_ITERABLE = "EMPTY_ITERABLE" # Used as a keyword to compare empty [] instead of None

    ValidChainObj = Term.LogicOp | Self

    class Chain(object):
        """
        This is a Double-Linked-List* of SearchExp <-> logical operator <-> SearchExp ...
        Allows linear parsing of an entire SearchExp
        """

        class Type(Enum):
            SEARCH_EXP = 'SearchExp'
            LOGICAL_OP = 'LogicalOperator'
            BRACKET_OPEN = 'Bracket_Open'
            BRACKET_CLOSE = 'Bracket_Close'

        # def __init__(self, searchExp:"SearchExp" = None, logicOp:"SearchExp.Term.CmpOp" = None) -> None:
        def __init__(self, chainVal:"SearchExp.ValidChainObj" = None, chainType:"SearchExp.Chain.Type" = None) -> None:
            "Creates a SearchExpChain"
            self.obj:"SearchExp.ValidChainObj" = chainVal
            # self.searchExp:SearchExp = searchExp or None
            # self.logicOp:SearchExp.Term.CmpOp = logicOp if not searchExp and logicOp else None

            self.type:"SearchExp.Chain.Type" = chainType

            self.next:"SearchExp.Chain" = None
            self.prev:"SearchExp.Chain" = None

        @staticmethod
        def CreateSearchExp(searchExp:"SearchExp" = None):
            return SearchExp.Chain(searchExp or SearchExp(), SearchExp.Chain.Type.SEARCH_EXP)
        
        @staticmethod
        def CreateLogicOp(logicalOp:"SearchExp.Term.LogicOp" = None):
            return SearchExp.Chain(logicalOp, SearchExp.Chain.Type.LOGICAL_OP)

        @property
        def searchExp(self) -> "SearchExp":
            """Return obj if SearchExp type link. 
                Will create init SearchExp if None"""
            if self.type == None:
                self.searchExp = SearchExp()
            
            if self.isSearchExp:
                return self.obj
            
        @searchExp.setter
        def searchExp(self, se:"SearchExp"):
            if self.type == None:
                self.type = SearchExp.Chain.Type.SEARCH_EXP
            
            if self.isSearchExp:
                self.obj = se
            else:
                raise Exception(f"Setting searchExp on invalid chain type {self.type}")
        
        @property
        def logicOp(self) -> "SearchExp.Term.LogicOp":
            if self.isLogicOp:
                return self.obj

        @logicOp.setter
        def logicOp(self, logicOp:"SearchExp.Term.LogicOp"):
            if self.type == None:
                self.type = SearchExp.Chain.Type.LOGICAL_OP
            
            if self.isLogicOp:
                self.obj = logicOp
            else:
                raise Exception(f"Setting logicOp on invalid chain type {self.type}")

        @property
        def isSearchExp(self) -> bool:
            "Return true if this chain is a SearchExp"
            return self.type == SearchExp.Chain.Type.SEARCH_EXP
        
        @property
        def isLogicOp(self) -> bool:
            "Return true if this chain is a logic operator"
            return self.type == SearchExp.Chain.Type.LOGICAL_OP
        
        @property
        def isEmpty(self) -> bool:
            "Return True if uninitialized"
            return self.obj == None

        def link(self, nextChain:"SearchExp.Chain") -> "SearchExp.Chain":
            """
            Link to next pointer.
            Must be the opposite of the current chain type
            """
            # NOTE: If I support NOT or I support brackets, this can't be true
            self.next = nextChain
            nextChain.prev = self
            
            return nextChain
        
        def preCalcValues(self) -> None:
            """Pre-calculate values+types in the searchExp Chain"""
            currChain = self
            while currChain:
                if currChain.isSearchExp:
                    currChain.obj.preCalcValue()
                    # currChain.searchExp.preCalcValue()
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
            return not self.isEmpty
        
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
        
        # @deprecated("Unused")
        def nextSearchType(self, searchTypeFlag:bool=True) -> "SearchExp.Chain":
            """
            Return the next searchType Chain
            Changing the searchTypeFlag will get an Operator Chain
            """
            currChain = self.next
            while currChain and (not currChain.isSearchExp if searchTypeFlag else currChain.isSearchExp):
                currChain = currChain.next
            return currChain
        
        def isSingleLinkValid(self) -> bool:
            """
            Check if THIS link/chain is valid. Used by isValid chains
            """
            if self.isEmpty:
                return False
            if self.isLogicOp:
                return True
            
            if self.isSearchExp:
                return self.obj.valid
        
        def isChainValid(self) -> bool:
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
                if currChain.isSearchExp and currChain.obj.valid:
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

    class CmpObj(object):
        """
        Contains a valid parsed object from user input value.
        This contains the expected parsed value, not the raw string and is parsed right before comparison
        """

        class ValueType(Enum):
            "Defines what type a compare object is"
            UNKNOWN = 0
            NUMBER = 1
            ABSTRACT_DATE = 2
            STRING = 3
            SEQUENCE = 4
            EMPTY_SEQ = 5
            BOOL = 6

            PythonTypeMap = nonmember({
                NUMBER: [float, int],
                STRING: [str],
                # SEQUENCE: [Sequence],
                # bool is not used
                # abstract date not complete 
            })

            def getPyTypes(self) -> Type:
                return self.PythonTypeMap[self]

        def __init__(self, val:Any, forceType:"SearchExp.CmpObj.ValueType"=ValueType.UNKNOWN) -> None:
            self.valType = forceType # Type of the value
            # True if sequence (list, tuple, set, etc) but NOT str
            self.isSeq = isinstance(val, Sequence) and not isinstance(val, str) # True if value is a list or set but not a string
            self.isEmptySeq:bool = None # True if value is an empty List or Set (but not empty str)
            self.val = val

            if self.isSeq:
                self.isEmptySeq = len(val) == 0
                if self.isEmptySeq:
                    self.valType = SearchExp.CmpObj.ValueType.EMPTY_SEQ
                elif self.valType == SearchExp.CmpObj.ValueType.UNKNOWN:
                    self.castType(type(val[0])) # infer type from first value
            else:
                self.castType(type(val))


        def castType(self, pythonType:Type):
            """Cast compare object type from Python type"""
            if pythonType in self.ValueType.STRING.getPyTypes():
                self.valType = SearchExp.CmpObj.ValueType.STRING
            elif pythonType in [int, float]:
                self.valType = SearchExp.CmpObj.ValueType.NUMBER
            # TODO: Abstract Date - needs a parser function linked here

        def convertToLowerIfNecessary(self) -> bool:
            "Convert string values to lower for comparisons"
            if self.valType == SearchExp.CmpObj.ValueType.STRING:
                if self.isSeq:
                    self.val = [str_val.lower() for str_val in self.val]
                else:
                    self.val = self.val.lower()
                return True
            return False

        def convertToSetIfNecessary(self) -> bool:
            "Convert sequences to set if necessary"
            # TODO: Certain comparisons could be faster without set conversion
            if self.isSeq: # and len(self.val) > 10:
                self.val = set(self.val)
                return True
            return False
        
        def normalize(self) -> None:
            "Convert values to easily compared values"
            self.convertToLowerIfNecessary()
            self.convertToSetIfNecessary()

    class CmpDate(object):
        """
        The internal relative date used for SearchExp comparisons.
        Allows an incomplete date string to be turned into proper datetime object
        Input is either a 
        1. relative date - represented by a timedelta
        2. absolute date - represented with datetime
        """

        class Unit(StrEnum):
            """
            These are the units available for relative dates.
            h = hours
            d = days
            w = weeks
            m = months
            y = years
            """

            HOURS = 'h'
            DAYS = 'd'
            WEEKS = 'w'
            MONTHS = 'm'
            YEARS = 'y'

            POSTFIX_SET = nonmember(set(HOURS+DAYS+WEEKS+MONTHS+YEARS))

        def __init__(self, date_list:List[int], abstract_val:int, abstract_unit:Unit) -> None:
            """
            Build a date from input.
            Date_List is a list of valid integers 
            """
            self.fixed_dt:datetime = None
            self.relative_td:timedelta = None
            if date_list:
                self.fixed_dt = datetime(minute=date_list[0], 
                                         hour=date_list[1],
                                         day=date_list[2],
                                         month=date_list[3],
                                         year=date_list[4])
            
            # elif abstract_val: 
            #     match abstract_unit:
            #         case SearchExp.CmpDate.DateUnit.HOURS:
            #             self.relative_td = timedelta(hours=abstract_val)
            #         case SearchExp.CmpDate.DateUnit.DAYS:
            #             self.relative_td = timedelta(days=abstract_val)
            #         case SearchExp.CmpDate.DateUnit.MONTHS:
            #             self.relative_td = timedelta(monthd=abstract_val)
            #         case SearchExp.CmpDate.DateUnit.YEARS:
            #             self.relative_td = timedelta(years=abstract_val)

        @staticmethod
        def BuildAbs(minute=None, hour=None, day=None, month=None, year=None):
            """
            Build absolute date like datetime but autofills incomplete input based on current date
            """
            curr_dt = datetime.now()
            # pivot_unit = None
            
            if minute == None:
                minute = 0
            if hour == None:
                hour = 0 # Representing 12 midnight
            # This time will never be in the future

            if day == None:
                day = curr_dt.day
            if month == None:
                month = curr_dt.month
            if year == None:
                year = curr_dt.year

            a_dt_params = [minute, hour, day, month, year]
            return SearchExp.CmpDate(date_list=a_dt_params)

    
    @staticmethod
    # @deprecated("CmpObj now does type check and casting")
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
    # @deprecated("CmpObj now does type check and casting")
    def IsNonStrIterable(value:Any) -> Type:
        return not isinstance(value, str) and isinstance(value, Iterable)

    class Parser(object):
        "Parsers strings to SearchExp and parsers user values to valid cmpObj objects"

        DIGIT_CHAR = set('1234567890')
        NUMERIC_CHAR = set('1234567890.-')
        DATESTR_CHAR = set('1234567890') # 12/04/23
        DATESTR_CONTROL = set('/:')
        ALPHANUM_PERIOD = set(ascii_letters+'.'+'1234567890')
        # R_DATESTR_TYPE = set('hdwmy')
        STR_NUM_MAPPING = {str(digit):digit for digit in range(0,10)}

        @staticmethod
        def castSingleDigit(lt:str):
            return SearchExp.Parser.STR_NUM_MAPPING[lt]
        
        @staticmethod
        def parseWithYAMLParser(value:str) -> Any:
            "Parse a SearchExp value to Python object (str, int, float or sequence of the previous)"
            # TODO: Writing a subset of YAML will make parsing much faster
            # However that might be days, and then I have to test it against YAML and it might be slow
            return yaml.load(value, Loader=yaml.SafeLoader)

        @staticmethod
        def parseWUserParser(value_str:str) -> Any:
            """
            Parse user-input to value (in order)
            int, float => num
            bool
            a_date or r_date
            str
            Sequence of [the above]

            dbl-quotes "" are only recognized at the start+end of string values.
            commas & square-brackets are control chars

            NOTE: I'm trying not to parse digits during the iteration but my brain 
            really disagrees so I'm doing it

            TODO: This requires more work than I want to do today.
            """

            if value_str == None:
                return None
            elif value_str == '':
                return ''
            
            IN_DBL_QUOTE_flag:bool = False # State for string-only
            
            WITHIN_SEQ:bool = False     # State for sequences
            IS_SEQ:bool = False         # sequence exists
            
            isValue:bool = False        # Non-empty value has been parsed
            parseNumeric:bool = True    # Parse digits of number
            isNumber:bool = True        # Parse int/float
            isDateStr:bool = True       # Parse date-str
            isBool:bool = True          # Parsing bool string*

            trailingSpaces:int = 0 # Remove trailing spaces for value eval
            
            numValue:int = None # All integers are stored here during evaluation
            fraction_loc:int = None # TODO: Don't do division until the return value

            dateValue:List[int] = None # date is stored here during evaluation

            retVal:List[str] = []   # Return value
            st_pt:int = 0   # Start pointer
            lt_pt:int = 0   # End pointer

            # TODO: I can also return the types for CmpObj from evaluation

            # TODO: Incremental creation for a_date is necessary since the evaluation can be checked early
            
            def addEvalValue(st_pt:int, ls_pt:int):
                nonlocal isNumber, fraction_loc, numValue
                currStr = value_str[st_pt:ls_pt]
                if currStr == '': return

                if isNumber:
                    if fraction_loc != None:
                        numValue /= (10 ** fraction_loc)
                    retVal.append(numValue)
                # elif isDateStr:
                #     retVal.append(currStr) # TODO: Datestr object creation
                else:
                    # remove leading quotes
                    currStr = currStr.strip()
                    retVal.append(currStr.strip(SearchExp.Term.ParseOp.DOUBLE_QUOTE))

                # Reset parser values
                isNumber = True
                numValue = None
                fraction_loc = None
            
            def iterInt(int_char:str, currNum:int=0):
                """
                Parse int/float from string. Exits if invalid
                """
                numValue = 0
                # for lt in int_char:
                if int_char not in SearchExp.Parser.NUMERIC_CHAR:
                    return None
                numValue = numValue * 10 + SearchExp.Parser.castSingleDigit(int_char)
                return numValue
            
            def parseDate(date_str) -> SearchExp.CmpDate:
                """
                Parse Date (relative or absolute) from string
                """
                class date_state(Enum):
                    DEFAULT = 0
                    DAY_MONTH = 1 # Unknown if num is a hour or month
                    MIN = 2
                    HOUR = 3
                    DAY = 4
                    MONTH = 5
                    YEAR = 6

                curr_state:date_state = date_state.DEFAULT
                hold_num:int = 0
                retVal:List[int] = [0,0,None, None, None]
                parse_flow:Dict[date_state,date_state] = {
                    date_state.MIN: date_state.HOUR,
                    date_state.HOUR: date_state.DAY,
                    date_state.DAY: date_state.MONTH,
                    date_state.MONTH: date_state.YEAR,
                }
                save_loc:Dict[date_state,int] = {
                    date_state.MIN: 0,
                    date_state.HOUR: 1,
                    date_state.DAY: 2,
                    date_state.MONTH: 3,
                    date_state.YEAR: 4,
                }

                curr_dt = datetime.now()

                for lt in date_str:
                    if lt in STRING_DIGITS:
                        hold_num = iterInt(lt, hold_num)
                    
                    # State change is occurring
                    if curr_state is date_state.DEFAULT:
                        if lt in [':', '/', ' ']:
                            if lt == ':':
                                curr_state = date_state.MIN
                            elif lt == ' ':
                                curr_state = date_state.HOUR
                            elif lt == '/':
                                curr_state = date_state.DAY_MONTH if hold_num <= 12 else date_state.DAY
                                retVal[save_loc[date_state.DAY]] = hold_num
                                continue
                        else:
                            return None # Failed parsing
                    
                    if curr_state is date_state.DAY_MONTH:
                        # Unclear if this is a day or month representation
                        # TODO: Base on user locale and don't check
                        if (hold_num <= 12):    # Assume its dd/mm by default
                            retVal[save_loc[date_state.MONTH]] = hold_num
                            return retVal
                        else: # its mm/yy or mm/yyyy
                            retVal[save_loc[date_state.MONTH]] = retVal[save_loc[date_state.DAY]]
                            retVal[save_loc[date_state.DAY]] = 1
                            if hold_num < 999:
                                year_off = curr_dt.year % 1000 * 1000
                                if (year_off + hold_num > curr_dt.year):
                                    year_off -= 1000
                                retVal[save_loc[date_state.YEAR]] = hold_num + year_off
                            else:
                                retVal[save_loc[date_state.YEAR]] = hold_num
                    else:
                        if lt in [':', '/', ' ']:
                            retVal[save_loc[curr_state]] = hold_num
                            hold_num = 0 # reset
                            curr_state = parse_flow[curr_state]
                        else:
                            return None
                        
                # Wait a sec- how did I get wrapped up in writing a date parser
                # Am I a fool?
                # Im letting datetime tell me when things are out of scope- cause 
                # I don't know why I'd code validating each min:hour day/month
                # TODO: Just say that date (full) is invalid and don't care why


            # -----
            # Full value parser
            # -----
            while (lt_pt < len(value_str)):
                curr_lt = value_str[lt_pt]
                
                # Control characters
                # ---
                if curr_lt == SearchExp.Term.ParseOp.DOUBLE_QUOTE:
                    if not IN_DBL_QUOTE_flag:
                        isNumber = False
                        isBool = False
                        isDateStr = False
                    IN_DBL_QUOTE_flag = not IN_DBL_QUOTE_flag # flip flag

                elif IN_DBL_QUOTE_flag:
                    isValue = True # every char is a value in quotes
                    pass # ignore all processing, count as string

                elif curr_lt == SearchExp.Term.ParseOp.SPACE and st_pt == lt_pt:
                    st_pt += 1          # skip leading spaces
                elif curr_lt == SearchExp.Term.ParseOp.SPACE and st_pt != lt_pt:
                    trailingSpaces += 1 # hold on trailing spaces

                elif curr_lt == SearchExp.Term.ParseOp.OPEN_SQ_BRACKET:
                    WITHIN_SEQ = True
                    IS_SEQ = True
                    st_pt = lt_pt+1

                elif WITHIN_SEQ and curr_lt in [SearchExp.Term.ParseOp.CLOSE_SQ_BRACKET, SearchExp.Term.ParseOp.COMMA]:
                    # SEQ_flag = False # TODO: Should be end of string
                    addEvalValue(st_pt, lt_pt)
                    st_pt = lt_pt+1 # skip ] & ,

                else: # Value Processing

                    # If its a bool, turn off number processing
                    # If a number/date, allow number processing
                    isValue = True
                    noBetweenSpace = not (trailingSpaces > 0)
                    ltIsDigit = curr_lt in STRING_DIGITS

                    # if numeric, add to numValue
                    if ltIsDigit and (isNumber or isDateStr):
                        numValue = 0 if numValue == None else numValue
                        numValue = numValue * 10 + SearchExp.Parser.castSingleDigit(curr_lt)
                        if fraction_loc != None:
                            fraction_loc += 1

                    # Numeric Evaluation for decimal
                    isNumber &= noBetweenSpace and curr_lt in SearchExp.Parser.NUMERIC_CHAR
                    if (curr_lt == SearchExp.Term.ParseOp.PERIOD):
                        if fraction_loc != None:
                            isNumber = False
                        fraction_loc = 0
                    
                    # if isNumber and curr_lt != SearchExp.Term.PERIOD:
                    #     numValue = 0 if numValue == None else numValue
                    #     numValue = numValue * 10 + SearchExp.castSingleDigit(curr_lt)
                    #     if fraction_loc != None:
                    #         fraction_loc += 1

                    # Date Evaluation
                    # NOTE: 
                    isDateStr &= noBetweenSpace and curr_lt in SearchExp.Parser.DATESTR_CONTROL
                    if (curr_lt == SearchExp.Term.ParseOp.BACK_SLASH):
                        # TODO: consume number, check for validality
                        pass


                lt_pt += 1
            
            addEvalValue(st_pt, lt_pt) # Add final value
            
            # Check if a sequence was found
            if len(retVal) == 1 and not WITHIN_SEQ:
                return retVal[0] # Incomplete
            else:
                return retVal


        # ===============================================================

        class TypeHint(object):
            "Contains type information pointing to string"

            def __init__(self, type:str, start_idx:int, end_idx:int):
                self.type = type
                self.span = (start_idx, end_idx)
            
            class THType(StrEnum):
                Obj = "ReadableObject"
                Prop = "ReadableProperty"
                Cmp = "ComparisonOperator"
                Val = "CompareValue"
                Lgc = "LogicalOperator"
                Bck = "Bracket"
                Optr = "Operator"
                Err = "KeyError"

                TextFormatMap = nonmember({
                    Obj: makeTextCharFormat(QColor("darkorange"), None),
                    Prop: makeTextCharFormat(QColor("Orange"), None),
                    Val: makeTextCharFormat(QColor("DarkTurquoise"), None),
                    Cmp: makeTextCharFormat(QColor("LightBlue"), None),
                    Optr: makeTextCharFormat(QColor("White"), None),
                    Err: makeTextCharFormat(QColor("DarkRed"), None)
                })

                def getTextFormat(self) -> "QTextCharFormat":
                    return self.TextFormatMap[self]

        TypeHintType:TypeAlias = TypeHint.THType

        
        # EOL:str = '\v' # vertical tab to end parsing

        class State(object):
            class Mode(Enum):
                Prop_Obj = 1
                Comparison = 2
                Value = 3
                Logical = 4
                Unknown = 5
                End = 6

            def __init__(self, parse_str:str, buildTypeHint:bool=True, start_mode=Mode.Prop_Obj):
                
                # EOL:str = '\v' # vertical tab to end parsing

                # self.parse_str:str = parse_str + EOL
                self.parse_str:str = parse_str
                self.mode:"SearchExp.Parser.State.Mode" = start_mode

                self.buildTypeHint:bool = buildTypeHint
                self.typeHintTyped:List["SearchExp.Parser.TypeHint"] = [] # List of type hints
                # typeHint:List[Tuple[int,int]] # Only parsed values

                self.lt_pt: int = -1  # Current letter pointer
                self.mode_pt: int = self.lt_pt+1    # Last letter pointer during mode change

                self.last_period: Optional[int] = None # Keep track of period for obj.prop

                self.in_dbl_quote: bool = False # Keep track of quoted strings
                self.bracketStack:List[SearchExp.Term.ParseOp] = [] # Stack of square brackets
                
                self.startChain: "SearchExp.Chain" = None   # Start of chain
                self.currChain: "SearchExp.Chain" = None   # chain being edited

            def initChain(self, chain):
                self.startChain = chain
                self.currChain = chain
                return self.currChain
            
            def addTypeHint(self, type:"SearchExp.Parser.TypeHint.THType", 
                            start_idx:int=None, end_idx:int=None):
                "Helper func to quickly add type hint"
                if self.buildTypeHint:
                    start_idx = start_idx or self.mode_pt
                    end_idx = end_idx or self.lt_pt+1
                    self.typeHintTyped.append(
                        SearchExp.Parser.TypeHint(type=type,
                                start_idx=start_idx, end_idx=end_idx))
            
            @property
            def currLt(self) -> str:
                "Current parsed letter"
                return self.parse_str[self.lt_pt]
        
            @property
            def peekLt(self) -> Optional[str]:
                "Peek next letter"
                in_len:bool = (self.lt_pt+1) < len(self.parse_str) 
                return None if not in_len else self.parse_str[self.lt_pt+1]

            def currStr(self) -> str:
                "Current string for this mode"
                return self.parse_str[self.mode_pt:self.lt_pt+1]
            
            def linkChain(self, newChain:"SearchExp.Chain") -> "SearchExp.Chain":
                "Add new SearchExp.Chain to chain"
                if not self.currChain:
                    self.initChain(newChain)
                else:
                    self.currChain = self.currChain.link(newChain)
                return self.currChain
            
            def ffwdSpaces(self) -> None:
                "Skip spaces at end of ParserState. Resets mode_start_pointer"
                while self.peekLt == SearchExp.Term.ParseOp.SPACE:
                    self.lt_pt += 1
                self.mode_pt = self.lt_pt+1 # reset string start

        StateMode:TypeAlias = State.Mode
        
        # Parse mode classes
        class AbstractParser(object):
            "Abstract class to parse state"
            
            @staticmethod
            def intraStateCheck(state:"SearchExp.Parser.State"):
                "Checks required to parse values correctly"
                pass

            @staticmethod
            def exitStateCheck(state:"SearchExp.Parser.State") -> bool:
                """If true is returned, state is finished. 
                Run leaveStateProcessor then run nextState"""
                pass
                
            @staticmethod
            def leaveStateProcessor(state:"SearchExp.Parser.State") -> bool:
                "Function to run when leaving state"
                pass

            @staticmethod
            def nextState(peek_lt:str) -> "SearchExp.Parser.State":
                "Determine next state based on next valid character"
                pass

            @classmethod
            def nextStateWithEnd(cls, state:"SearchExp.Parser.State") -> "SearchExp.Parser.State":
                "Wrapper for next state that also handles End of String"
                peekLt = state.peekLt
                if peekLt == None:
                    cls.endState(state) # at end of string, just exit
                    return SearchExp.Parser.State.Mode.End
                else:
                    return cls.nextState(peekLt)

            @classmethod
            def endState(cls, state:"SearchExp.Parser.State"):
                """
                Executed when end of string is reached. 
                By default calls the exitState check, but can perform extra logic
                """
                cls.leaveStateProcessor(state)
                state.mode = SearchExp.Parser.State.Mode.End

            @classmethod
            def ProcessMode(cls, state:"SearchExp.Parser.State"):
                "Process state in order"

                if state.peekLt == None:
                    cls.endState(state)
                    return
                
                # state will always be a valid character
                cls.intraStateCheck(state) # perform validations on 
                if cls.exitStateCheck(state):
                    cls.leaveStateProcessor(state)
                    state.ffwdSpaces() # skip spaces to next letter
                    state.mode = cls.nextStateWithEnd(state)
                
                state.lt_pt += 1

        class LogicalParser(AbstractParser):
            "Logical Letter Parser"
            
            @staticmethod
            def exitStateCheck(state:"SearchExp.Parser.State") -> bool:
                return state.peekLt not in SearchExp.Term.LogicOp.ALL
            
            @staticmethod
            def leaveStateProcessor(state):
                logicalOpStr:str = state.currStr()
                if logicalOpStr in SearchExp.Term.LogicOp.ALL:
                    lgcOp:SearchExp.Term.LogicOp = SearchExp.Term.LogicOp(logicalOpStr)
                    if state.currChain and state.currChain.isLogicOp:
                        state.currChain.logicOp = lgcOp
                    else:    
                        state.linkChain(SearchExp.Chain.CreateLogicOp(lgcOp))
                    
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Lgc)
                else:
                    print("Invalid logic operator") # TODO: Add error message in type hint, 
                    # should never happen since logic op is 1 letter
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Err)
            
            @staticmethod
            def nextState(peek_lt:str) -> "SearchExp.Parser.State.Mode":
                if peek_lt in SearchExp.Term.CmpOp.LT_OF_COMPARISON:
                    return SearchExp.Parser.State.Mode.Comparison
                elif peek_lt in SearchExp.Term.LogicOp.ALL:
                    return SearchExp.Parser.State.Mode.Logical
                else:
                    return SearchExp.Parser.State.Mode.Prop_Obj

                
        class ComparisonParser(AbstractParser):
            "Comparison Operator Parser"

            @staticmethod
            def exitStateCheck(state:"SearchExp.Parser.State") -> bool:
                return state.peekLt not in SearchExp.Term.CmpOp.LT_OF_COMPARISON

            @staticmethod
            def leaveStateProcessor(state:"SearchExp.Parser.State"):
                cmpOpStr:str = state.currStr()
                if cmpOpStr in SearchExp.Term.CmpOp.ALL:
                    cmpOp:SearchExp.Term.CmpOp = SearchExp.Term.CmpOp(cmpOpStr)
                    if not state.currChain or not state.currChain.isSearchExp:
                        state.linkChain(SearchExp.Chain.CreateSearchExp())
                    state.currChain.searchExp.compareOp = cmpOp
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Cmp)
                else:
                    print("Invalid compare operator")
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Err)
                    # TODO: Error message in type hint

            @staticmethod
            def nextState(peek_lt:str) -> "SearchExp.Parser.State.Mode":
                if peek_lt in SearchExp.Term.CmpOp.LT_OF_COMPARISON:
                    return SearchExp.Parser.State.Mode.Comparison
                elif peek_lt in SearchExp.Term.LogicOp.ALL:
                    return SearchExp.Parser.State.Mode.Logical
                else:
                    return SearchExp.Parser.State.Mode.Value
                
        class PropDotObjParser(AbstractParser):
            "Property_Object Parser"
            @staticmethod
            def intraStateCheck(state):
                if state.currLt == SearchExp.Term.ParseOp.PERIOD: # keep track of period
                    if state.last_period != None: # TODO: Ignore right now but this is an error
                        pass
                    
                    if len(state.currStr()[:-1]) > 0: # Ensure obj str exists
                        if not state.currChain or not state.currChain.isSearchExp:
                            state.linkChain(SearchExp.Chain.CreateSearchExp())
                        state.currChain.searchExp.obj = state.currStr()[:-1]
                        state.addTypeHint(SearchExp.Parser.TypeHint.THType.Obj,
                                    state.mode_pt, state.lt_pt-1) # exclude period
                    state.last_period = state.lt_pt

            @staticmethod
            def exitStateCheck(state:"SearchExp.Parser.State") -> bool:
                return state.peekLt not in SearchExp.Parser.ALPHANUM_PERIOD
            
            @staticmethod
            def leaveStateProcessor(state:"SearchExp.Parser.State"):
                if not state.currChain or not state.currChain.isSearchExp:
                    state.linkChain(SearchExp.Chain.CreateSearchExp())
                # offset to exclude period
                st = state.last_period+1 if state.last_period != None else state.mode_pt
                prop = state.parse_str[st:state.lt_pt+1]
                if prop:
                    state.currChain.searchExp.prop = prop
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Prop,
                                        st, state.lt_pt+1)
                else:
                    # TODO: No prop is an error.
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Err)
                state.last_period = None
            
            @staticmethod
            def nextState(peek_lt:str):
                if peek_lt in SearchExp.Term.CmpOp.ALL: # Valid
                    return SearchExp.Parser.State.Mode.Comparison
                elif peek_lt in SearchExp.Term.LogicOp.ALL:
                    # Parser Error, new Logical Operator
                    return SearchExp.Parser.State.Mode.Logical
                else:
                    # Parser Error, comparison symbol expected
                    return SearchExp.Parser.State.Mode.Value


        class ValueParser(AbstractParser):
            "ValueParser Parser"

            @staticmethod
            def intraStateCheck(state):
                # Keep track of square brackets and quoted strings
                if state.peekLt == SearchExp.Term.ParseOp.DOUBLE_QUOTE:
                    state.in_dbl_quote = not state.in_dbl_quote
                    return

                if state.in_dbl_quote:
                    return # ignore everything until outside string
                
                if state.peekLt == SearchExp.Term.ParseOp.OPEN_SQ_BRACKET:
                    state.bracketStack.append(SearchExp.Term.ParseOp.OPEN_SQ_BRACKET)
                    # TODO: Add bracket typehint
                elif state.peekLt == SearchExp.Term.ParseOp.CLOSE_SQ_BRACKET:
                    # Find and pop latest if exist, otherwise ignore
                    state.bracketStack.pop()
                    # TODO: Add bracket typehint

            @staticmethod
            def exitStateCheck(state:"SearchExp.Parser.State") -> bool:
                INVALID_UNQUOTED = set(
                    [SearchExp.Term.ParseOp.SPACE.value]).union(SearchExp.Term.CmpOp.LT_OF_COMPARISON.union(SearchExp.Term.LogicOp.ALL))
                # TODO Put in a better spot
                if state.in_dbl_quote:
                    return False
                return len(state.bracketStack) == 0 and state.peekLt in INVALID_UNQUOTED
                # return not state.in_dbl_quote and len(state.bracketStack) == 0 and \
                #     state.peekLt in INVALID_UNQUOTED

            @staticmethod
            def leaveStateProcessor(state:"SearchExp.Parser.State"):
                if state.in_dbl_quote: # still in quoted string
                    pass    # TODO: This is an error

                if state.bracketStack: # brackets are not closed
                    pass # TODO: This is also an error
                    
                if not state.currChain or not state.currChain.isSearchExp:
                    state.linkChain(SearchExp.Chain.CreateSearchExp())
                
                state.addTypeHint(SearchExp.Parser.TypeHint.THType.Val)
                state.currChain.searchExp.value = state.currStr()
                state.bracketStack.clear()
                state.in_dbl_quote = False
            
            @staticmethod
            def nextState(peek_lt:str):
                if peek_lt in SearchExp.Term.CmpOp.ALL: # Valid
                    return SearchExp.Parser.State.Mode.Comparison
                elif peek_lt in SearchExp.Term.LogicOp.ALL:
                    # Parser Error, new Logical Operator
                    return SearchExp.Parser.State.Mode.Logical
                else:
                    # Parser Error, comparison symbol expected
                    return SearchExp.Parser.State.Mode.Value

        @staticmethod
        def SetInitState(parse_str:str):
            """
            From string start, set the initial ParserState mode for a SearchExp obj
            If string should start from a specific state, set that manually instead
            """
            
            state = SearchExp.Parser.State(parse_str=parse_str)
            state.ffwdSpaces()
            if state.peekLt == None:
                state.mode = SearchExp.Parser.StateMode.End
            else:
                # logic parser is the expected start state transition
                state.mode = SearchExp.Parser.LogicalParser.nextState(state.peekLt)
            return state

        @staticmethod
        def ParseSearchExpStr(search_string:str, includeTypeHint=False
                ) -> Tuple["SearchExp.Chain", List[Union[int, int]]]:
            """
            Updated SearchExp Parser

            Tries a simple effort parsing of the expression using the user
            parser for value parsing
            """

            EOL:str = '\v' # vertical tab to end parsing
            search_string = search_string + EOL

            def ffwdSpaces():
                while search_string[state.lt_pt] == SearchExp.Term.ParseOp.SPACE:
                    state.lt_pt += 1
                    state.mode_pt = state.lt_pt

            def currStr():
                return search_string[state.mode_pt:state.lt_pt]
            
            def peek():
                return search_string[state.lt_pt+1]
            
            # Start variables and parsing
            state = SearchExp.Parser.State(includeTypeHint=includeTypeHint)
            state.initChain(SearchExp.Chain())
            ffwdSpaces() # Skip leading spaces

            while (state.lt_pt < len(search_string)):
                
                curr_lt:str = search_string[state.lt_pt]
                
                if state.mode in [SearchExp.Parser.State.Mode.Prop_Obj]:
                    if curr_lt == SearchExp.Term.ParseOp.PERIOD: # keep track of period
                        if state.last_period != None: # TODO: Ignore right now but this is an error
                            pass

                        if len(currStr()) > 0: # Ensure obj str exists
                            state.currChain.CreateSearchExp()
                            state.currChain.searchExp.obj = currStr() # exclude period
                            state.addTypeHint(SearchExp.Parser.TypeHint.THType.Obj,
                                        state.mode_pt, state.lt_pt-1)
                        state.last_period = state.lt_pt
                    # End of prop, save value
                    elif curr_lt not in SearchExp.Parser.ALPHANUM_PERIOD:
                        state.currChain.CreateSearchExp() # cast to searchExp
                        [st, ed] = [state.mode_pt, state.lt_pt] \
                            if state.last_period == None else \
                            [state.last_period, state.lt_pt]
                        
                        state.currChain.searchExp.prop = search_string[st:ed]
                        state.last_period = None

                        if curr_lt == SearchExp.Term.ParseOp.SPACE:
                            ffwdSpaces()

                        if curr_lt in SearchExp.Term.CmpOp.ALL: # Valid
                            state.changeMode(SearchExp.Parser.State.Mode.Comparison)
                        elif curr_lt in SearchExp.Term.LogicOp.ALL:
                            # Parser Error, new Logical Operator
                            state.changeMode(SearchExp.Parser.State.Mode.Logical)
                        else:
                            # Parser Error, comparison symbol expected
                            state.changeMode(SearchExp.Parser.State.Mode.Value)
                
                elif state.mode == SearchExp.Parser.State.Mode.Comparison:
                    if curr_lt not in SearchExp.Term.CmpOp.LT_OF_COMPARISON:
                        compareOpStr:str = state.currStr(search_string)
                        cmpOp:SearchExp.Term.CmpOp = SearchExp.Term.CmpOp(compareOpStr) # TODO: Assert here?
                        if cmpOp == None:
                            print("Invalid compare operator")
                        state.currChain.searchExp.compareOp = cmpOp

                        state.addTypeHint(SearchExp.Parser.TypeHint.THType.Cmp)
                        if curr_lt == SearchExp.Term.ParseOp.SPACE:
                            ffwdSpaces()

                        nextStates = [SearchExp.Parser.State.Mode.Value, SearchExp.Parser.State.Mode.Logical, SearchExp.Parser.State.Mode.Comparison]

                elif state.mode == SearchExp.Parser.State.Mode.Logical:
                    if curr_lt not in SearchExp.Term.LogicOp.ALL:
                        logicalOpStr = state.currStr(search_string)
                        lgcOp:SearchExp.Term.LogicOp = SearchExp.Term.LogicOp(logicalOpStr) # TODO: Assert here?
                        if lgcOp == None:
                            print("Invalid logic operator")
                        state.linkChain(SearchExp.Chain.CreateLogicOp(lgcOp))

                elif state.mode == SearchExp.Parser.State.Mode.Value:
                    # Custom parser to parse quotes & square brackets naively
                    # Quits on space/logical thats not in the closure
                    pass


                    


    # =======================================
    # Eval methods
    # =======================================
    
    @staticmethod
    def Eval(compValues:List[Any], searchExpChain:"SearchExp.Chain", discardInvalid:bool=False) -> bool:
        """
        Evaluate an entire SearchExp Chain comparing each value from a stack
        Returns bool if the SearchExpChain matches all values.
        Fails fast with AND logic operators. Returns fast with OR logic.
        NOTE: Parser doesn't handle brackets or NOT brackets

        compValues is a List of values to compare vs each SearchExp in the chain
        searchExpChain is the chain to eval
        discardInvalid: If true, invalid SearchExp & operators are ignored during evaluation, allowing for partial matches
        """

        evalBuffer:List[bool] = []
        compareValueCopy:List[Any] = compValues.copy() # shallow copy
        logicOp:SearchExp.Term.CmpOp = None
        currChain:SearchExp.Chain = searchExpChain

        while currChain:
            if currChain.isSearchExp:
                if currChain.isSingleLinkValid():
                    currChain.obj.preCalcValue()
                    evalBuffer.append(SearchExp.EvalSearchExp2(compareValueCopy.pop(0), currChain.obj))
                elif not discardInvalid:
                    evalBuffer.append(False)
                else:
                    logicOp = None # Pop logicOp, treat first as empty
            elif currChain.isLogicOp:
                # TODO: Check logicOp is empty before overwrite
                logicOp = currChain.obj
                compareValueCopy.pop(0)
                # NOTE: If brackets are added, simply recurse when bracket found and return answer

                if logicOp == SearchExp.Term.LogicOp.Or and evalBuffer[-1] == True or \
                    logicOp == SearchExp.Term.LogicOp.And and evalBuffer[-1] == False:
                    # Shortcut, skip the next searchExp 
                    logicOp = None
                    # TODO: Why is the previous value not popped? 
                    if currChain.next.isSearchExp:
                        currChain = currChain.next
                        if currChain: 
                            currChain = currChain.next # Skip to next chain
                        continue
            else:
                raise Exception(f"Invalid chainType {currChain.type} detected, exiting")
            
            # Evaluate VAL1 logic_OP VAL2 and reduce
            # TODO: With brackets, recurse
            if logicOp and len(evalBuffer) > 1:
                ans:bool = None
                val1:bool = evalBuffer.pop(-1)
                val2:bool = evalBuffer.pop(-1)
                if logicOp == SearchExp.Term.LogicOp.And:
                    ans = val1 and val2
                elif logicOp == SearchExp.Term.LogicOp.Or:
                    ans = val1 or val2
                logicOp = None
                evalBuffer.append(ans)
        
            currChain = currChain.next
            
        # Finished evaluating
        if len(evalBuffer) == 1:
            return evalBuffer[-1]
        else:
            raise Exception(f"Failed to parse SearchExp.Chain, final buffer {evalBuffer}")

    @staticmethod
    # @deprecated("Use EvalSearchExp2 instead, this uses old compare functions")
    def EvalSearchExp(compValue:Any, searchExp:"SearchExp") -> bool:
        """
        Deprecated; This uses the older eval system & old comparison functions

        Compares external value to a SearchExp using it's own value
        
        Performs many operations to determine type & valid comparisons
        compValue == None (null) will return False
        Invalid comparisons will return False
        See Implement Notes for more details.
        """

        searchCompOp:"SearchExp.Term.CmpOp" = searchExp.compareOp

        if compValue == None: # NOTE: Having None (YAML null) = never matches
            return False

        compIsList:bool = SearchExp.IsNonStrIterable(compValue)
        compType:Type = SearchExp.DetermineVariableType(compValue)

        if searchCompOp in SearchExp.Term.CmpOp.NUMERIC_COMPARISON:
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
        if searchCompOp in SearchExp.Term.CmpOp.SEQUENCE_COMPARISON and \
            (not compIsList and not evalIsList):
            raise ValueError(f"For the comparison {searchCompOp}, the either {searchValue} or {compValue} is not a sequence.")
        
        # If [...] = N (number), return len([..]) = N
        if compIsList and evalType in SearchExp.NUMERIC_TYPES and searchCompOp in SearchExp.Term.CmpOp.EQUAL_ALL:
            return SearchExp.CompareValue(SearchExp.Term.CmpOp.Equals, len(compValue), searchValue)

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
            if searchCompOp in SearchExp.Term.CmpOp.EQUAL_ALL:
                return SearchExp.CompareValue(SearchExp.Term.CmpOp.Has, compValue, searchValue)
            elif searchCompOp == SearchExp.Term.CmpOp.NotEquals:
                return SearchExp.CompareValue(SearchExp.Term.CmpOp.NotHas, compValue, searchValue)
            
            elif searchCompOp in SearchExp.Term.CmpOp.NUMERIC_COMPARISON:
                return SearchExp.SeqCompareValue(compValue, searchValue, searchCompOp)
                
            elif searchCompOp == SearchExp.Term.CmpOp.Has:
                return SearchExp.SeqCompareValue(compValue, searchValue)
            elif searchCompOp == SearchExp.Term.CmpOp.NotHas:
                return not SearchExp.SeqCompareValue(compValue, searchValue)

            raise NotImplemented("This operation is not handled by the eval")
            
        
        elif not compIsList and evalIsList:
            # Swap check of equals all
            if searchCompOp in SearchExp.Term.CmpOp.EQUAL_ALL:
                return SearchExp.CompareValue(SearchExp.Term.CmpOp.Has, searchValue, compValue)
            elif searchCompOp in SearchExp.Term.CmpOp.NotEquals:
                return SearchExp.CompareValue(SearchExp.Term.CmpOp.NotHas, searchValue, compValue)

            elif searchCompOp in SearchExp.Term.CmpOp.NUMERIC_COMPARISON:
                raise ValueError(f"Cannot use numeric op {searchCompOp} on Type op Sequence")
        
        elif evalIsList and compIsList:
            if searchCompOp in SearchExp.Term.CmpOp.EQUAL_ALL or \
                searchCompOp in SearchExp.Term.CmpOp.NotEquals:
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
        
        searchCompOp:SearchExp.Term.CmpOp = searchExp.compareOp

        propCmpObj:SearchExp.CmpObj = SearchExp.CmpObj(propValue)
        compCmpObj:SearchExp.CmpObj = SearchExp.CmpObj(searchExp.preCalcValue())

        # if propCmpObj.isSeq and not compCmpObj.isSeq and searchCompOp in SearchExp.Term.Operator

        # Take the operator, determine valid comparisons
        if searchCompOp in SearchExp.Term.CmpOp.DIRECT_COMPARISON:
            # TODO: A_dt needs its own comparison operator
            retVal = SearchExp.EqualsComparisonHandler(propCmpObj, compCmpObj)
            if searchCompOp == SearchExp.Term.CmpOp.NotEquals:
                retVal = not retVal
            return retVal
        
        elif searchCompOp == SearchExp.Term.CmpOp.Approx:
            return SearchExp.ApproxComparisonHandler(propCmpObj, compCmpObj)
        
        elif searchCompOp in SearchExp.Term.CmpOp.NUMERIC_COMPARISON:
            return SearchExp.NumericComparisonHandler(propCmpObj, compCmpObj, searchCompOp)
        
        elif searchCompOp == SearchExp.Term.CmpOp.Range:
            return SearchExp.RangeComparisonHandler(propCmpObj, compCmpObj, searchCompOp)
        
        elif searchCompOp in SearchExp.Term.CmpOp.SEQUENCE_COMPARISON:
            retVal = SearchExp.SequenceComparisonHandler(propCmpObj, compCmpObj)
            if searchCompOp == SearchExp.Term.CmpOp.NotHas:
                retVal = not retVal
            return retVal

    @staticmethod
    def EqualsComparisonHandler(lCmpObj:"SearchExp.CmpObj", rCmpObj:"SearchExp.CmpObj"):
        """
        Handle left == right comparisons
        """
        
        if lCmpObj.valType == rCmpObj.valType: # Valid comparison
            # If string turn to lower, if seq, turn to set
            if lCmpObj.valType == SearchExp.CmpObj.ValueType.STRING or \
            lCmpObj.valType == SearchExp.CmpObj.ValueType.SEQUENCE:
                lCmpObj.normalize()
                rCmpObj.normalize()
            
            return lCmpObj.val == rCmpObj.val
        elif rCmpObj.valType == SearchExp.CmpObj.ValueType.NUMBER:
            if lCmpObj.isSeq: # or lCmpObj.valType == SearchExp.CmpObj.ValueType.STRING:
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
        if propValType.valType == SearchExp.CmpObj.ValueType.STRING:
            # TODO: Fuzzy match with a % leftSide match (leven distance maybe?)
            # Shares N amount of letters?
            return SearchExp.StringApproxComparisonHandler(propValType.val, compValType.val)
        
        elif propValType.valType == SearchExp.CmpObj.ValueType.NUMBER:
            high_num = compValType.val * (1+SearchExp.NUMERIC_APPROX)
            low_num = compValType.val * (1-SearchExp.NUMERIC_APPROX)
            return high_num > propValType.val > low_num # this is valid Python btw, hype
        
        # TODO: a_dt comparison
        
        # elif propValType.isEmptySeq:   # TODO: Review
        #     return True
        
        elif propValType.valType == SearchExp.CmpObj.ValueType.SEQUENCE:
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
        propCmpObj.valType == SearchExp.CmpObj.ValueType.STRING and \
        compCmpObj.valType == SearchExp.CmpObj.ValueType.STRING:
            return compCmpObj.val in propCmpObj.val # string includes

        elif propCmpObj.isSeq and compCmpObj.isSeq:
            return compCmpObj.val <= propCmpObj.val # set includes (TODO: test performance)
        
        elif propCmpObj.isSeq and not compCmpObj.isSeq:
            return compCmpObj.val in propCmpObj.val
        
        elif compCmpObj.isSeq and not propCmpObj.isSeq:     # Reverse comparison? (might be moved to new op)
            return propCmpObj.val in compCmpObj.val
        
        # TODO: Implement abstract date thingy
        elif propCmpObj.valType in [SearchExp.CmpObj.ValueType.ABSTRACT_DATE]:
            pass

        raise Exception(f'Invalid sequence has comparison')

    @staticmethod
    def RangeComparisonHandler(propCmpObj:"SearchExp.CmpObj", compCmpObj:"SearchExp.CmpObj") -> bool:
        """
        Compare propVal <> [compValLow, compValHigh]
        becoming compValLow <= propVal <= compValHigh 
        """
        if (compCmpObj.valType != SearchExp.CmpObj.ValueType.NUMBER 
            or not compCmpObj.isSeq 
            or len(compCmpObj.val) != 2):
            raise Exception(f"Invalid value was used in comparison operator {compCmpObj.val}")
        if propCmpObj.valType != SearchExp.CmpObj.ValueType.NUMBER:
            raise Exception(f"PropCmpObj for range operator must be a number")
        
        sortedVals = compCmpObj.val.sort()
        # TODO: Need to compare the actual string for the 
        return sortedVals[0] < propCmpObj.val < sortedVals[1]
        # raise NotImplemented("Not implemented yet, wait for brackets")

    @staticmethod
    def NumericComparisonHandler(propCmpObj:"SearchExp.CmpObj", compCmpObj:"SearchExp.CmpObj", numOp:"SearchExp.Term.CmpOp"):
        """
        Compare propVal * compVal.
        Here * can be >, <, >=, <=
        """

        # Right-hand operand must be a number.
        if compCmpObj.valType != SearchExp.CmpObj.ValueType.NUMBER:
            return False

        # If seq or str, cast to length
        if propCmpObj.isSeq or propCmpObj.valType == SearchExp.CmpObj.ValueType.STRING:
            propCmpObj.val = len(propCmpObj.val)
        elif propCmpObj.valType != SearchExp.CmpObj.ValueType.NUMBER:
            raise Exception(f"Prop value {propCmpObj.val} is not a valid sequence or number")
        
        return SearchExp.NumericEquation(propCmpObj.val, compCmpObj.val, numOp)

    @staticmethod
    def NumericEquation(leftVal:Tuple[int|float], rightVal:Tuple[int|float], numOp:"SearchExp.Term.CmpOp") -> bool:
        "Do left * right & etc"
        if numOp == SearchExp.Term.CmpOp.GreaterEquals:
            return leftVal >= rightVal
        elif numOp == SearchExp.Term.CmpOp.GreaterThan:
            return leftVal >  rightVal
        elif numOp == SearchExp.Term.CmpOp.LessEquals:
            return leftVal <= rightVal
        elif numOp == SearchExp.Term.CmpOp.LessThan:
            return leftVal <  rightVal
        
        raise Exception(f"Wrong operand sent {numOp}")
    
    @staticmethod
    # @deprecated("Used for testing purposes only")
    def TestValueCompare(val1, val2, cmp):
        """
        Test function for quick Python variable comparisons
        """
        # valObj = SearchExp.CmpObj(val1)
        # val2Obj = SearchExp.CmpObj(val2)
        se = SearchExp.ParseText(f'prop {cmp} {val2}')
        return SearchExp.EvalSearchExp2(val1, se.obj)
    
    ## --------------------- old comparisons -------------

    @staticmethod
    # @deprecated("Use SequenceComparisonHandler")
    def SeqCompareValue(leftSeq:Any, rightVal:Any, compOp:Term.CmpOp=Term.CmpOp.Equals) -> bool:
        """
        Check through sequence and determine if rightVal is within sequence"""

        # NOTE: Only equals/not equals/approx comparisons
        for leftVal in leftSeq:
            if SearchExp.CompareValue(compOp, leftVal, rightVal):
                return True
        return False
    
    @staticmethod
    # @deprecated("CompareVal object can natively compare any types within a set or sequence")
    def SeqSetContains(leftSeq:Any, rightSeq:Any):
        """
        Check if rightSeq is a subset of leftSeq
        """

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
    # @deprecated("Comparisons are managed per operator instead of 1 big function")
    def CompareValue(searchCompOp:"SearchExp.Term.CmpOp", leftVal:Any, rightVal:Any) -> bool:
        """
        Compare 2 values using an operator. 
        Assumptions is values are type-checked and operating well
        """

        # rightIsList:bool = isinstance(rightVal, list)

        if isinstance(leftVal, str):
            leftVal = leftVal.lower().strip()
        
        if isinstance(rightVal, str):
            rightVal = rightVal.lower().strip()

        
        if searchCompOp in SearchExp.Term.CmpOp.EQUAL_ALL:
            return leftVal == rightVal
        elif searchCompOp == SearchExp.Term.CmpOp.NotEquals:
            return leftVal != rightVal
        
        elif searchCompOp == SearchExp.Term.CmpOp.Approx:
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
            
        elif searchCompOp in SearchExp.Term.CmpOp.NUMERIC_COMPARISON:
            parseString:str = f"{leftVal} {searchCompOp} {rightVal}"
            return eval(parseString, None) # NOTE: has no access to global variables

        elif searchCompOp == SearchExp.Term.CmpOp.Has:
            return rightVal in leftVal
        elif searchCompOp == SearchExp.Term.CmpOp.NotHas:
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
        SearchExp String parser

        Logic is as follows
        1. Consume all letters until a PERIOD or CMP_OP
        2. Once a space or non-cmp_op letter is reached, check if it is valid.
            If not, assume its malformed and continue
        3. All letters are consumed as 1 cmp value until LOGIC_OP is reached
        4. Consume OP like cmp_op, then continue until non-logic is found.
        
        Returns 
        1. a Tuple of SearchExps Chains
        2. type-hint of indexes so the string can be styled
        """
        # Oh look, another parser
        # TODO: Brackets, Double Quotes, edge cases are not supported currently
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

            if currChain.isEmpty and readMode != SearchExp.ReadMode.Logical: # Create new chain for prop
                currChain.obj = SearchExp.Chain.CreateSearchExp()

            deferLetterMovement = True
            # spaceOffset = 0
            track_pt = lt_pt

        while (lt_pt < string_len):
            s_lt:str = search_string[lt_pt] if lt_pt < string_len else EOL # current string being parsed
            # NOTE: Python treats 0 as falsy
            
            str_end:int = lt_pt  - spaceOffset  # end of parsed word with trailing spaces removed
            op_end:int = lt_pt                  # end of parsed word
            # op= lt_pt or lt_pt+buffer (lt is always excluded)
            # non-char= lt_pt-space or lt_pt-space+buffer

            # Looking for prop or value
            if readMode in [SearchExp.ReadMode.Pre_Prop, SearchExp.ReadMode.Pre_Value]: 
                
                if s_lt in SearchExp.Term.CmpOp.LT_OF_COMPARISON: # Found comparison operator before finding next word
                    if not currChain.isEmpty and not currChain.isSearchExp: # Skipping Value|Prop to new SearchExp
                        currChain = currChain.link(SearchExp.Chain.CreateSearchExp()) # Create a new chain separating it from operator
                    changeMode(SearchExp.ReadMode.Comparison)
                
                elif s_lt in SearchExp.Term.LogicOp.ALL: # Change to logical mode, didn't find prop/value
                    changeMode(SearchExp.ReadMode.Logical)

                elif s_lt != SearchExp.Term.ParseOp.SPACE: # word found, change to Prop/Value readMode
                    if readMode == SearchExp.ReadMode.Pre_Prop:
                        if not currChain.isEmpty and not currChain.isSearchExp: # separating it from last operator/searchExp
                            currChain = currChain.link(SearchExp.Chain.CreateSearchExp())
                    nextStringReadMode:SearchExp.ReadMode = \
                        SearchExp.ReadMode.Prop if (readMode == SearchExp.ReadMode.Pre_Prop) else SearchExp.ReadMode.Value
                    changeMode(nextStringReadMode)

            # Object + Property retrieval
            elif readMode == SearchExp.ReadMode.Prop: 
                if s_lt == SearchExp.Term.ParseOp.PERIOD: # Get obj
                    if lt_pt-track_pt > 0: # only add if object str > 0
                        currChain.searchExp.obj = search_string[track_pt:str_end] # exclude period
                        if includeTypeHint:
                            typeHint.append([track_pt, str_end])
                    track_pt = skipSpaces(search_string, lt_pt+1) # no defer flag and skip period char
                    # Stay in prop mode until COMPARISON is hit

                elif s_lt==EOL or s_lt in SearchExp.Term.CmpOp.LT_OF_COMPARISON: # Prop found, save value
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
                if s_lt==EOL or s_lt not in SearchExp.Term.CmpOp.LT_OF_COMPARISON:
                    compareOp:str = search_string[track_pt:op_end] # TODO: Use Enum or class?
                    currChain.searchExp.compareOp = compareOp

                    if includeTypeHint:
                        typeHint.append([track_pt, op_end])
                    lt_pt = skipSpaces(search_string, lt_pt)
                    changeMode(SearchExp.ReadMode.Pre_Value)

            # Get value
            elif readMode == SearchExp.ReadMode.Value: # Value 
                if s_lt==EOL or s_lt in SearchExp.Term.LogicOp.ALL:
                    currChain.searchExp.value = search_string[track_pt:str_end]

                    if includeTypeHint:
                        typeHint.append([track_pt, str_end])
                    changeMode(SearchExp.ReadMode.Logical)

            # Logical operator
            elif readMode == SearchExp.ReadMode.Logical: 
                if s_lt==EOL or s_lt not in SearchExp.Term.LogicOp.ALL:
                    logicOp = search_string[track_pt:op_end]
                    
                    if currChain.isEmpty:
                        currChain.obj = logicOp
                    else:
                        currChain = currChain.link(SearchExp.Chain.CreateLogicOp(logicOp))
                    
                    if includeTypeHint:
                        typeHint.append([track_pt, op_end])

                    lt_pt = skipSpaces(search_string, lt_pt)
                    changeMode(SearchExp.ReadMode.Pre_Prop)

            if s_lt == SearchExp.Term.ParseOp.SPACE:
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