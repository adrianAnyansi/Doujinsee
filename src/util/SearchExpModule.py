from datetime import datetime, timedelta
from typing import (Any, Optional, Self, Sequence, Type, Sequence, 
                    Iterable, Tuple, List, Union, 
                    Set, Dict, Type, TypeAlias)
import yaml
from util.FuzzyMatchModule import FuzzyMatch
from enum import Enum, StrEnum, nonmember
from dds_utils import getFirstTrue, getFirstTrueEl, skipSpaces, makeTextCharFormat
import logging
from PyQt6.QtGui import QColor, QTextCharFormat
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
            RangeRE = '<>='
            RangeLRE = '<=>='
            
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
            RANGE_COMPARISON = nonmember(set([Range, RangeRE, RangeLE, RangeLRE]))
            
            ALL = nonmember(set.union(EQUAL_ALL, NEAR_DIRECT_COMPARISON, 
                                      NUMERIC_COMPARISON, SEQUENCE_COMPARISON, RANGE_COMPARISON))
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

    PropType = float | int | str | datetime | bool
    PropTypeNSeq = PropType | List[PropType]
    
    # ValidType = float | int | str | bool
    # AllValidType = ValidType | Sequence[ValidType]

    # class PropTypeConstant(object):
    #     NUMERIC = [datetime, float, int]

    #     NUMERIC_APPROX = 0.1
    #     NUMERIC_APPROX_LOW = 1-NUMERIC_APPROX
    #     NUMERIC_APPROX_HIGH = 1+NUMERIC_APPROX
    #     SEQ_APPROX = 0.1
    #     DT_APPROX = timedelta(weeks=1)

    def __init__(self, search_str:str=None) -> None:
        """
        Init props
        Creates a SearchExp object for comparison
        """

        self.obj:str = None         # str of comic/volume/etc, readable type
        self.prop:str = None        # Needs to be string for getattr
        self.compareOp:"SearchExp.Term.CmpOp" = None   # Operator
        self.value:str = None       # String representation of Python object
        self.calcValue:"SearchExp.PropType" = None   # Valid Python valid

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

    ValidChainObj = Term.LogicOp | Self # Self is the SearchExp itself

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

            self.next:Optional["SearchExp.Chain"] = None
            self.prev:Optional["SearchExp.Chain"] = None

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

        # NOTE: This is helpful to iterate known searchChains but dont do this lol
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
        
        def __repr__(self):
            if self.isSearchExp:
                val = f'{self.searchExp}'
            elif self.logicOp:
                val = f'-{self.logicOp}-'
            else:
                val = self.obj
            next_str = str(self.next) if self.next != None else ''
            return f'<{val}>-{next_str}'
        
        def clone(self):
            "Return shallow copy of object"
            return SearchExp.Chain(self.obj, self.type)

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
                # Check both sides contain a SearchExp
                # NOTE: Dont do position checks here
                return self.logicOp != None
            
            if self.isSearchExp:
                return self.obj.valid
            
        # ============= Chain validation functions =================================
        
        def isChainValid(self) -> bool:
            """
            Return True if all links in the chain are valid objects.
            Order is ignored
            """
            currChain = self
            while currChain:
                if not currChain.isSingleLinkValid():
                    return False
                currChain = currChain.next
            return True
    
    # class TextFormat(object):
    #     """
    #     Coloring scheme for different parts of SearchExps
    #     """
    #     OBJ             = makeTextCharFormat(QColor("darkorange"), None)
    #     PROP            = makeTextCharFormat(QColor("Orange"), None)
    #     VALUE           = makeTextCharFormat(QColor("DarkTurquoise"), None)
    #     COMPAREOP       = makeTextCharFormat(QColor("LightBlue"), None)
    #     OPERATOR        = makeTextCharFormat(QColor("White"), None)
    #     KeyError        = makeTextCharFormat(QColor("DarkRed"), None)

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
            # SEQUENCE = 4
            EMPTY_SEQ = 5
            BOOL = 6

            PythonTypeMap = nonmember({
                NUMBER: [float, int],
                STRING: [str],
                # SEQUENCE: [Sequence],
                BOOL: [bool], # Currently unused since userParser can't evaluate it
                # abstract date not complete 
            })

            def getPyTypes(self) -> Type:
                return self.PythonTypeMap[self.value]
            

        def __init__(self, val:"SearchExp.PropTypeNSeq", forceType:"SearchExp.CmpObj.ValueType"=ValueType.UNKNOWN) -> None:
            self.valType:SearchExp.CmpObj.ValueType = forceType # Type of the value
            # True if sequence (list, tuple, set, etc) but NOT str
            self.isSeq:bool = isinstance(val, Sequence) and not isinstance(val, str) # True if value is a list or set but not a string
            self.isEmptySeq:bool = None # True if value is an empty List or Set (but not empty str)
            self.val:SearchExp.PropTypeNSeq = val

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
                    self.val = [str(str_val).lower() for str_val in self.val]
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

                def getTextFormat(self) -> QTextCharFormat:
                    return self.TextFormatMap[self]

        TypeHintType:TypeAlias = TypeHint.THType

        class State(object):
            class ParseMode(Enum):
                Prop_Obj = 1
                Comparison = 2
                Value = 3
                Logical = 4
                Unknown = 5
                End = 6

            def __init__(self, parse_str:str, buildTypeHint:bool=True, start_mode=ParseMode.Prop_Obj):
                
                self.parse_str:str = parse_str
                self.mode:"SearchExp.Parser.State.ParseMode" = start_mode

                self.buildTypeHint:bool = buildTypeHint
                self.typeHintTyped:List["SearchExp.Parser.TypeHint"] = [] # List of type hints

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
                if self.currChain == None:
                    self.initChain(newChain)
                else:
                    self.currChain = self.currChain.link(newChain)
                return self.currChain
            
            def ffwdSpaces(self) -> None:
                "Skip spaces at end of ParserState. Resets mode_start_pointer"
                while self.peekLt == SearchExp.Term.ParseOp.SPACE:
                    self.lt_pt += 1
                self.mode_pt = self.lt_pt+1 # reset string start

            
            def linkNewSearchExpIfNeeded(self, valueType:"SearchExp.Parser.TypeHint.THType") -> None:
                """
                Create a SearchExp if 
                1. currChain DNE
                2. currChain has value higher/equal to new value
                """
                SearchExpOrder = { # NOTE: Declaring in method due to class limitations
                    SearchExp.Parser.TypeHint.THType.Val: 4,
                    SearchExp.Parser.TypeHint.THType.Cmp: 3,
                    SearchExp.Parser.TypeHint.THType.Prop: 2,
                    SearchExp.Parser.TypeHint.THType.Obj: 1,
                }

                if self.currChain == None or not self.currChain.isSearchExp:
                    self.linkChain(SearchExp.Chain.CreateSearchExp())
                    return
                
                searchExp = self.currChain.searchExp
                tests:List[Tuple[Any, int]] = [
                    (searchExp.value, 4),
                    (searchExp.compareOp, 3),
                    (searchExp.prop, 2),
                    (searchExp.obj, 1)
                ]
                highestVal = next((item[1] for item in tests if item[0] != None), 0)
                newVal = SearchExpOrder[valueType]

                if (highestVal >= newVal): # SearchExp already has values, create new
                    self.linkChain(SearchExp.Chain.CreateSearchExp())
                else:
                    pass # current parser is fine
                

        StateMode:TypeAlias = State.ParseMode
        
        # ------------- Parse mode classes ------------------------------------------
        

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
                    # cls.endState(state) # at end of string, just exit
                    # end of string but already completed state, exit
                    return SearchExp.Parser.State.ParseMode.End
                else:
                    return cls.nextState(peekLt)

            @classmethod
            def endState(cls, state:"SearchExp.Parser.State"):
                """
                Executed when end of string is reached. 
                By default calls the exitState check, but can perform extra logic
                """
                cls.leaveStateProcessor(state)
                state.mode = SearchExp.Parser.State.ParseMode.End

            @classmethod
            def ProcessMode(cls, state:"SearchExp.Parser.State"):
                "Process state in order"

                # Checks EOS during parsing
                if state.peekLt == None:
                    cls.endState(state)
                    return
                
                # state will always be a valid character
                cls.intraStateCheck(state) # perform validations on 
                if cls.exitStateCheck(state):
                    cls.leaveStateProcessor(state)
                    state.ffwdSpaces() # skip spaces to next letter
                    state.mode = cls.nextStateWithEnd(state)
                    return
                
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
                    # if state.currChain and state.currChain.isLogicOp:
                    #     state.currChain.logicOp = lgcOp
                    # else:    
                    # Always create new logicOp for logicOp
                    state.linkChain(SearchExp.Chain.CreateLogicOp(lgcOp))
                    
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Lgc)
                else:
                    print("Invalid logic operator") # TODO: Add error message in type hint, 
                    # should never happen since logic op is 1 letter
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Err)
            
            @staticmethod
            def nextState(peek_lt:str) -> "SearchExp.Parser.State.ParseMode":
                if peek_lt in SearchExp.Term.CmpOp.LT_OF_COMPARISON:
                    return SearchExp.Parser.State.ParseMode.Comparison
                elif peek_lt in SearchExp.Term.LogicOp.ALL:
                    return SearchExp.Parser.State.ParseMode.Logical
                else:
                    return SearchExp.Parser.State.ParseMode.Prop_Obj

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
                    state.linkNewSearchExpIfNeeded(SearchExp.Parser.TypeHint.THType.Cmp)
                    # if not state.currChain or not state.currChain.isSearchExp:
                    #     state.linkChain(SearchExp.Chain.CreateSearchExp())
                    state.currChain.searchExp.compareOp = cmpOp
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Cmp)
                else:
                    print("Invalid compare operator")
                    state.addTypeHint(SearchExp.Parser.TypeHint.THType.Err)
                    # TODO: Error message in type hint

            @staticmethod
            def nextState(peek_lt:str) -> "SearchExp.Parser.State.ParseMode":
                # TODO: technically value can start with < or & but I want to override
                if peek_lt in SearchExp.Term.CmpOp.LT_OF_COMPARISON:
                    return SearchExp.Parser.State.ParseMode.Comparison
                
                elif peek_lt in SearchExp.Term.LogicOp.ALL:
                    return SearchExp.Parser.State.ParseMode.Logical
                else:
                    return SearchExp.Parser.State.ParseMode.Value
                
        class PropDotObjParser(AbstractParser):
            "Property_Object Parser"
            @staticmethod
            def intraStateCheck(state):
                if state.currLt == SearchExp.Term.ParseOp.PERIOD: # keep track of period
                    if state.last_period != None: # TODO: Ignore right now but this is an error
                        pass
                    
                    if len(state.currStr()[:-1]) > 0: # Ensure obj str exists
                        state.linkNewSearchExpIfNeeded(SearchExp.Parser.TypeHint.THType.Obj)
                        # if not state.currChain or not state.currChain.isSearchExp:
                        #     state.linkChain(SearchExp.Chain.CreateSearchExp())
                        state.currChain.searchExp.obj = state.currStr()[:-1]
                        state.addTypeHint(SearchExp.Parser.TypeHint.THType.Obj,
                                    state.mode_pt, state.lt_pt-1) # exclude period
                    state.last_period = state.lt_pt

            @staticmethod
            def exitStateCheck(state:"SearchExp.Parser.State") -> bool:
                return state.peekLt not in SearchExp.Parser.ALPHANUM_PERIOD
            
            @staticmethod
            def leaveStateProcessor(state:"SearchExp.Parser.State"):
                state.linkNewSearchExpIfNeeded(SearchExp.Parser.TypeHint.THType.Prop)
                # if not state.currChain or not state.currChain.isSearchExp:
                #     state.linkChain(SearchExp.Chain.CreateSearchExp())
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
                    return SearchExp.Parser.State.ParseMode.Comparison
                elif peek_lt in SearchExp.Term.LogicOp.ALL:
                    # Parser Error, new Logical Operator
                    return SearchExp.Parser.State.ParseMode.Logical
                else:
                    # Parser Error, comparison symbol expected
                    return SearchExp.Parser.State.ParseMode.Value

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
                    
                state.linkNewSearchExpIfNeeded(SearchExp.Parser.TypeHint.THType.Val)
                # if not state.currChain or not state.currChain.isSearchExp:
                #     state.linkChain(SearchExp.Chain.CreateSearchExp())
                
                state.addTypeHint(SearchExp.Parser.TypeHint.THType.Val)
                state.currChain.searchExp.value = state.currStr()
                state.bracketStack.clear()
                state.in_dbl_quote = False
            
            @staticmethod
            def nextState(peek_lt:str):
                if peek_lt in SearchExp.Term.CmpOp.ALL: # Valid
                    return SearchExp.Parser.State.ParseMode.Comparison
                elif peek_lt in SearchExp.Term.LogicOp.ALL:
                    # Parser Error, new Logical Operator
                    return SearchExp.Parser.State.ParseMode.Logical
                else:
                    # Parser Error, comparison symbol expected
                    return SearchExp.Parser.State.ParseMode.Prop_Obj

        PARSER_MAPPING:Dict[Enum, AbstractParser] = {
            State.ParseMode.Logical: LogicalParser,
            State.ParseMode.Comparison: ComparisonParser,
            State.ParseMode.Prop_Obj: PropDotObjParser,
            State.ParseMode.Value: ValueParser
        }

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
        
        DEBUG_FLAG = True # when true, outputs parser state changes
        
        @staticmethod
        def ParseSearchExpStr(search_string:str, includeTypeHint=False
                ) -> Tuple["SearchExp.Chain", List[TypeHint]]:
            """
            Updated SearchExp Parser

            Tries a simple effort parsing of the expression using the user
            parser for value parsing
            """

            if len(search_string) == 0:
                return None, []
            
            parseState = SearchExp.Parser.SetInitState(search_string)
            parseState.buildTypeHint = includeTypeHint

            if SearchExp.Parser.DEBUG_FLAG:
                    print(f"Start mode to {parseState.mode} at {parseState.peekLt}")

            # Loop until we reach an invalid parser or end
            while(parseState.mode != SearchExp.Parser.StateMode.End):
                currMode = parseState.mode
                currParser = SearchExp.Parser.PARSER_MAPPING.get(currMode)
                while(parseState.mode == currMode):
                    currParser.ProcessMode(parseState)

                if SearchExp.Parser.DEBUG_FLAG:
                    print(f"Swap mode to {parseState.mode} at {parseState.peekLt}, SE:{parseState.currChain}")

                # TODO: Should still check mode maybe?
                # if parseState.mode == SearchExp.Parser.StateMode.End:
                #     return parseState.startChain, parseState.typeHintTyped
                if parseState.mode == SearchExp.Parser.StateMode.Unknown:
                    raise Exception('parseState is in an invalid state??')
            
            return parseState.startChain, parseState.typeHintTyped

    ParserMode: TypeAlias = Parser.State.ParseMode

    # =======================================
    # Eval methods
    # =======================================

    class Evaluator(object):
        """
        Responsible for taking the SearchExpChain and the userValue and returns if the comparison matches.
        """

        class Constants(object):
            "Constants for the Evaluation parser"
            NUMERIC_APPROX = 0.1
            NUMERIC_APPROX_LOW = 1-NUMERIC_APPROX
            NUMERIC_APPROX_HIGH = 1+NUMERIC_APPROX
            SEQ_APPROX = 0.1
            STR_APPROX_LEN = 0.33
            DT_APPROX = timedelta(weeks=1)

        class State(Enum):
            operator = 23

        @staticmethod
        def ValidateChain(searchExpChain:"SearchExp.Chain", getPartial:bool=False) -> "SearchExp.Chain":
            """
            Take a chain and return a chain with all valid links.
            if getPartial, return the most valid Chain possible
            """

            class ChainState(Enum):
                LOGIC_OP = 1
                SEARCHEXP = 2
                # OPEN_BRACKET = 3
                # CLOSE_BRACKET = 4

            # VALID_STATE_TRANSITION = {
            #     ChainState.LOGIC_OP: [ChainState.SEARCHEXP],
            #     ChainState.SEARCHEXP: [ChainState.LOGIC_OP],
            # }

            # TODO: I'll need a state transition map to handle brackets
            # Valid state transitions
            # SEARCHEXP -> [LOGIC_OP, CLOSE_BRACKET*]
            # LOGIC_OP -> [SEARCHEXP, OPEN_BRACKET]
            # OPEN_BRACKET -> SEARCHEXP
            # CLOSE_BRACKET -> LOGIC_OP

            if searchExpChain == None:
                return None

            state:int = ChainState.SEARCHEXP
            trackChain:Optional[SearchExp.Chain] = searchExpChain
            partialChain:Optional[SearchExp.Chain] = None
            lastChain:Optional[SearchExp.Chain] = None

            # TODO: Update logic when bracket is introduced

            def addToPartial(validChain:SearchExp.Chain):
                nonlocal partialChain, getPartial
                if not getPartial:
                    return
                if partialChain == None:
                    partialChain = validChain.clone()
                else:
                    partialChain = partialChain.link(validChain.clone())
            
            while(trackChain != None):
                # LogicOp chain position is invalid
                if state == ChainState.SEARCHEXP and trackChain.isLogicOp:
                    if not getPartial:
                        return None
                    # else: # Partial: skip this chain
                    #     continue

                # SearchExp chain position is invalid
                elif state == ChainState.LOGIC_OP and trackChain.isSearchExp:
                    if not getPartial:
                        return None
                    # Partial: add an OR operator
                    addToPartial(
                        SearchExp.Chain.CreateLogicOp(SearchExp.Term.LogicOp.Or))
                    state = ChainState.SEARCHEXP
                
                # Only order & searchExp.valid is checked
                if state == ChainState.LOGIC_OP and trackChain.isLogicOp:
                    # This is too low-level to determine if the logicOp is valid.
                    state = ChainState.SEARCHEXP
                    if getPartial:
                        addToPartial(trackChain)

                if state == ChainState.SEARCHEXP and trackChain.isSearchExp:
                    if trackChain.searchExp.valid:  # Ensure valid
                        addToPartial(trackChain)
                        state = ChainState.LOGIC_OP
                    else:
                        # too low level to recover the SearchExp content
                        if not getPartial:
                            return None
                        # trackChain = trackChain.next # Partial: skip chain

                lastChain = trackChain
                trackChain = trackChain.next # eval next chain

            # last link in fullChain cannot be logicOp for non-partial
            if not getPartial and lastChain.isLogicOp:
                return None
                
            # remove last chain, by parse rule this should be valid
            # partial has a different chain than lastChain, so this may be different from lastChain
            if partialChain.isLogicOp:
                partialChain = partialChain.prev
                partialChain.next = None

            if getPartial:
                # iterate to start
                while (partialChain.prev != None):
                    partialChain = partialChain.prev
                return partialChain
            else:
                return searchExpChain

        @staticmethod
        def EvalChain(compValues:List["SearchExp.PropTypeNSeq"], 
                 validSearchExpChain:"SearchExp.Chain") -> bool:
            """
            Evaluate an multiple SearchExp Chains comparing 1 value per SearchExp
            Returns bool if the SearchExpChain matches all values.
            Returns fast with AND / OR logic operators.
            NOTE: Parser doesn't handle brackets YET, don't have a use case

            compValues is a List of PropTypeNSeq values to compare to SearchExp in chain
            searchExpChain is the chain to eval. This should be valid to match to compValues & values
            discardInvalid: If true, use the partial match of SearchExp.Chain instead of failFast
            """

            evalBuffer:List[bool] = []
            compareValueCopy:List[SearchExp.PropTypeNSeq] = compValues.copy() # shallow copy
            logicOp:SearchExp.Term.LogicOp = None
            currChain:SearchExp.Chain = validSearchExpChain

            def boolFunc(val1, val2):
                "Evaluate boolean function"
                if logicOp == SearchExp.Term.LogicOp.And:
                    return val1 and val2
                elif logicOp == SearchExp.Term.LogicOp.Or:
                    return val1 or val2

            while currChain != None:
                # NOTE: If open bracket, recurse with following chain
                # If close bracket, return evalBuffer
                if currChain.isSearchExp:
                    currChain.searchExp.preCalcValue()
                    evalBuffer.append(
                        SearchExp.Evaluator.EvalSearchExp(compareValueCopy.pop(0), currChain.obj)
                    )
                elif currChain.isLogicOp:
                    logicOp = currChain.logicOp
                    compareValueCopy.pop(0) # Why did I pop this?
                    
                    # OR / AND shortcut
                    if ( logicOp == SearchExp.Term.LogicOp.Or and      evalBuffer[-1] or
                         logicOp == SearchExp.Term.LogicOp.And and not evalBuffer[-1]):
                       logicOp = None
                       # skip following SearchExp & logicOp* (if exists)
                       currChain = currChain.next.next if currChain.next else currChain.next 
                else:
                    raise Exception(f"Invalid chainType {currChain.type} detected, exiting")
                    
                # Evaluate <Bool1> <logicOp> <Bool2> and reduce
                if logicOp and len(evalBuffer) > 1:
                    evalBuffer.append(
                        boolFunc([evalBuffer.pop(-1), evalBuffer.pop(-1)])
                    )
                    logicOp = None
                
                currChain = currChain.next

    
        @staticmethod
        def Eval(compValues:List["SearchExp.PropTypeNSeq"], 
                 searchExpChain:"SearchExp.Chain", discardInvalid:bool=False) -> bool:
            """
            Evaluate an entire SearchExp Chain comparing each value from a stack
            Returns bool if the SearchExpChain matches all values.
            Returns fast with AND / OR logic operators.
            NOTE: Parser doesn't handle brackets or NOT brackets

            compValues is a List of typed values to compare vs each SearchExp in the chain
            searchExpChain is the chain to eval
            discardInvalid: If true, use the partial match of SearchExp.Chain instead of failFast
            """

            evalBuffer:List[bool] = []
            compareValueCopy:List[SearchExp.PropTypeNSeq] = compValues.copy() # shallow copy
            logicOp:SearchExp.Term.CmpOp = None
            currChain:SearchExp.Chain = searchExpChain

            while currChain:
                if currChain.isSearchExp:
                    if currChain.isSingleLinkValid():
                        currChain.obj.preCalcValue()
                        evalBuffer.append(SearchExp.Evaluator.EvalSearchExp(compareValueCopy.pop(0), currChain.obj))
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
        def EvalSearchExp(propValue:Any, searchExp:"SearchExp") -> bool:
            """
            Compares external value (propValue) to 
                a valid SearchExp internal value with its comparison operator
            See Implementation Notes for exact comparisons
            """
            
            searchCompOp:SearchExp.Term.CmpOp = searchExp.compareOp

            propCmpObj:SearchExp.CmpObj = SearchExp.CmpObj(propValue)
            compCmpObj:SearchExp.CmpObj = SearchExp.CmpObj(searchExp.preCalcValue())

            # Take the operator, determine valid comparisons
            if searchCompOp in SearchExp.Term.CmpOp.DIRECT_COMPARISON:
                # TODO: A_dt needs its own comparison operator
                retVal = SearchExp.Evaluator.EqualsComparisonHandler(propCmpObj, compCmpObj)
                if searchCompOp == SearchExp.Term.CmpOp.NotEquals:
                    retVal = not retVal
                return retVal
            
            elif searchCompOp == SearchExp.Term.CmpOp.Approx:
                return SearchExp.Evaluator.ApproxComparisonHandler(propCmpObj, compCmpObj)
            
            elif searchCompOp in SearchExp.Term.CmpOp.NUMERIC_COMPARISON:
                return SearchExp.Evaluator.NumericComparisonHandler(propCmpObj, compCmpObj, searchCompOp)
            
            elif searchCompOp == SearchExp.Term.CmpOp.RANGE_COMPARISON:
                return SearchExp.Evaluator.RangeComparisonHandler(propCmpObj, compCmpObj, searchCompOp)
            
            elif searchCompOp in SearchExp.Term.CmpOp.SEQUENCE_COMPARISON:
                retVal = SearchExp.Evaluator.SequenceComparisonHandler(propCmpObj, compCmpObj)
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
                if lCmpObj.valType == SearchExp.CmpObj.ValueType.STRING:
                    lCmpObj.normalize()
                    rCmpObj.normalize()
                
                return lCmpObj.val == rCmpObj.val
            elif rCmpObj.valType == SearchExp.CmpObj.ValueType.NUMBER:
                if lCmpObj.isSeq:
                    return len(lCmpObj.val) == rCmpObj.val
                else:
                    return False
            else:
                return False

        @staticmethod
        def ApproxComparisonHandler(propValObj:"SearchExp.CmpObj", compValObj:"SearchExp.CmpObj"):
            """
            Compares leftVal ~ rightVal.
            This has a complicated resolution
            """

            if propValObj.valType != compValObj.valType:
                return False
            
            # Compare values with type-specific resolution
            if propValObj.valType == SearchExp.CmpObj.ValueType.STRING:
                # TODO: Fuzzy match with a % leftSide match (leven distance maybe?)
                # Shares N amount of letters?
                return SearchExp.Evaluator.StringApproxComparisonHandler(propValObj.val, compValObj.val)
            
            elif propValObj.valType == SearchExp.CmpObj.ValueType.NUMBER:
                high_num = compValObj.val * (1+SearchExp.Evaluator.Constants.NUMERIC_APPROX)
                low_num = compValObj.val * (1-SearchExp.Evaluator.Constants.NUMERIC_APPROX)
                return high_num > propValObj.val > low_num # this is valid Python btw, hype
            
            # TODO: a_dt comparison
            
            # FIXME: ValueType.Sequence is deprecated
            elif propValObj.isSeq:
                # PropValSeq shares >90% of compValSeq
                propValObj.normalize()
                compValObj.normalize()
                commonSet = compValObj.val & propValObj.val # set intersection
                return (len(commonSet)/len(propValObj)) > (1-SearchExp.Evaluator.Constants.SEQ_APPROX)
            
        @staticmethod
        def StringApproxComparisonHandler(strA:str, strB:str):
            """
            Compares strA ~ strB
            Tries to match 80% of letters in each (after lower())
            """
            a_len = len(strA)
            b_len = len(strB)
            LEN_APPROX = min(a_len, b_len) * SearchExp.Evaluator.Constants.STR_APPROX_LEN
            if abs(a_len - b_len) > LEN_APPROX:
                return False

            lt_hash = {}
            for lt in strA.lower():
                lt_hash.setdefault(lt, 0)
                lt_hash[lt] += 1
            
            # unique_lt_size = len(lt_hash)
            
            for lt in strB.lower():
                # lt_chg = 1 if lt in lt_hash else -1
                lt_hash.setdefault(lt, 0)
                lt_hash[lt] -= 1

            missing_lt_num = sum([abs(lt_hash[lt]) for lt in lt_hash])
            
            return missing_lt_num < LEN_APPROX * 1.7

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
        def RangeComparisonHandler(propCmpObj:"SearchExp.CmpObj", compCmpObj:"SearchExp.CmpObj", rangeObj:"SearchExp.Term.CmpOp") -> bool:
            """
            Compare propVal <> [compValLow, compValHigh]
            the sequence is sorted first.
            <>   ==>    a <  b <  c
            <=>  ==>    a <= b <  c
            <>=  ==>    a <  b <= c
            <=>= ==>    a <= b <= c
            becoming compValLow < propVal < compValHigh 
            """
            if (compCmpObj.valType != SearchExp.CmpObj.ValueType.NUMBER 
                or not compCmpObj.isSeq 
                or len(compCmpObj.val) != 2):
                raise Exception(f"Invalid value was used in comparison operator {compCmpObj.val}")
            if propCmpObj.valType != SearchExp.CmpObj.ValueType.NUMBER:
                raise Exception(f"PropCmpObj for range operator must be a number")
            
            sortedVals = sorted(compCmpObj.val)

            if rangeObj == SearchExp.Term.CmpOp.Range:
                return sortedVals[0] < propCmpObj.val < sortedVals[1]
            elif rangeObj == SearchExp.Term.CmpOp.RangeLE:
                return sortedVals[0] <= propCmpObj.val < sortedVals[1]
            elif rangeObj == SearchExp.Term.CmpOp.RangeRE:
                return sortedVals[0] < propCmpObj.val <= sortedVals[1]
            elif rangeObj == SearchExp.Term.CmpOp.RangeLRE:
                return sortedVals[0] <= propCmpObj.val <= sortedVals[1]
            else:
                raise NotImplemented("Not implemented")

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
            
            return SearchExp.Evaluator.NumericEquation(propCmpObj.val, compCmpObj.val, numOp)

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
        def TestValueCompare(val1:"SearchExp.PropTypeNSeq", val2:"SearchExp.CmpObj", cmp:"SearchExp.Term.CmpOp"):
            """
            Test function for quick Python variable comparisons
            Simple val1 <cmp> val2
            """
            se = SearchExp.ParseText(f'prop {cmp} {val2}')
            return SearchExp.Evaluator.EvalSearchExp(val1, se.obj)

    # See implementation notes for full details
    @staticmethod
    def Parse(search_string:str, includeTypeHint=False
            ) -> Tuple["SearchExp.Chain", List["SearchExp.Parser.TypeHint"]]:
        """
        Parser helper function to parse string to SearchExp.Chain + TypeHint
        """
        return SearchExp.Parser.ParseSearchExpStr(
            search_string=search_string, 
            includeTypeHint=includeTypeHint)
    
    def Eval(compValues:List["SearchExp.PropTypeNSeq"], 
                 validSearchExpChain:"SearchExp.Chain") -> bool:
        """
        Evaluator helper function to evaluate compValues to a SearchExp.Chain
        """
        return SearchExp.Evaluator.EvalChain(
            compValues=compValues, 
            validSearchExpChain=validSearchExpChain)

    # # See implementation notes for full details
    # @staticmethod
    # def Parse(search_string:str, includeTypeHint=False) -> Tuple["SearchExp.Chain", List[Union[int,int]]]:
    #     """
    #     SearchExp String parser

    #     Logic is as follows
    #     1. Consume all letters until a PERIOD or CMP_OP
    #     2. Once a space or non-cmp_op letter is reached, check if it is valid.
    #         If not, assume its malformed and continue
    #     3. All letters are consumed as 1 cmp value until LOGIC_OP is reached
    #     4. Consume OP like cmp_op, then continue until non-logic is found.
        
    #     Returns 
    #     1. a Tuple of SearchExps Chains
    #     2. type-hint of indexes so the string can be styled
    #     """
    #     # Oh look, another parser
    #     # TODO: Brackets, Double Quotes, edge cases are not supported currently
    #     # Search string returns best match and will ignore failures

    #     if len(search_string) == 0:
    #         return None, []
        
    #     readMode = SearchExp.ReadMode.Pre_Prop # start looking for a prop
    #     EOL = '\v' # vertical tab is declared as EOL to make it easy for parser
    #     search_string += EOL

    #     track_pt = 0 # Start of word pointer
    #     lt_pt = skipSpaces(search_string, 0) # End word pointer; Skip leading spaces
    #     deferLetterMovement = False # switch to new readMode without advancing lt pointer

    #     string_len:int = len(search_string)
    #     spaceOffset:int = 0 # keep track of trailing spaces

    #     # retVal:List[SearchExp] = [] # NOTE: SearchExp include Op
    #     currChain:SearchExp.Chain = SearchExp.Chain()
    #     startChain:SearchExp.Chain = currChain # keep reference
    #     typeHint:List[Tuple[int,int]] = [] # NOTE: Only parsed values

    #     def changeMode(rm:SearchExp.ReadMode):
    #         nonlocal readMode, deferLetterMovement, spaceOffset, track_pt, lt_pt
    #         readMode = rm

    #         if currChain.isEmpty and readMode != SearchExp.ReadMode.Logical: # Create new chain for prop
    #             currChain.obj = SearchExp.Chain.CreateSearchExp()

    #         deferLetterMovement = True
    #         # spaceOffset = 0
    #         track_pt = lt_pt

    #     while (lt_pt < string_len):
    #         s_lt:str = search_string[lt_pt] if lt_pt < string_len else EOL # current string being parsed
    #         # NOTE: Python treats 0 as falsy
            
    #         str_end:int = lt_pt  - spaceOffset  # end of parsed word with trailing spaces removed
    #         op_end:int = lt_pt                  # end of parsed word
    #         # op= lt_pt or lt_pt+buffer (lt is always excluded)
    #         # non-char= lt_pt-space or lt_pt-space+buffer

    #         # Looking for prop or value
    #         if readMode in [SearchExp.ReadMode.Pre_Prop, SearchExp.ReadMode.Pre_Value]: 
                
    #             if s_lt in SearchExp.Term.CmpOp.LT_OF_COMPARISON: # Found comparison operator before finding next word
    #                 if not currChain.isEmpty and not currChain.isSearchExp: # Skipping Value|Prop to new SearchExp
    #                     currChain = currChain.link(SearchExp.Chain.CreateSearchExp()) # Create a new chain separating it from operator
    #                 changeMode(SearchExp.ReadMode.Comparison)
                
    #             elif s_lt in SearchExp.Term.LogicOp.ALL: # Change to logical mode, didn't find prop/value
    #                 changeMode(SearchExp.ReadMode.Logical)

    #             elif s_lt != SearchExp.Term.ParseOp.SPACE: # word found, change to Prop/Value readMode
    #                 if readMode == SearchExp.ReadMode.Pre_Prop:
    #                     if not currChain.isEmpty and not currChain.isSearchExp: # separating it from last operator/searchExp
    #                         currChain = currChain.link(SearchExp.Chain.CreateSearchExp())
    #                 nextStringReadMode:SearchExp.ReadMode = \
    #                     SearchExp.ReadMode.Prop if (readMode == SearchExp.ReadMode.Pre_Prop) else SearchExp.ReadMode.Value
    #                 changeMode(nextStringReadMode)

    #         # Object + Property retrieval
    #         elif readMode == SearchExp.ReadMode.Prop: 
    #             if s_lt == SearchExp.Term.ParseOp.PERIOD: # Get obj
    #                 if lt_pt-track_pt > 0: # only add if object str > 0
    #                     currChain.searchExp.obj = search_string[track_pt:str_end] # exclude period
    #                     if includeTypeHint:
    #                         typeHint.append([track_pt, str_end])
    #                 track_pt = skipSpaces(search_string, lt_pt+1) # no defer flag and skip period char
    #                 # Stay in prop mode until COMPARISON is hit

    #             elif s_lt==EOL or s_lt in SearchExp.Term.CmpOp.LT_OF_COMPARISON: # Prop found, save value
    #                 # FIXME: This logic is bad.
    #                 # FIXME: This can still fail since ! individually is not valid
    #                 # So I might add not lol
    #                 # First its doing a single compare against 2-letter words
    #                 # 2nd when there are collisions like !() or !\w, it can't backtrack.
    #                 currChain.searchExp.prop = search_string[track_pt:str_end]
    #                 if includeTypeHint:
    #                     typeHint.append([track_pt, str_end])
    #                 changeMode(SearchExp.ReadMode.Comparison)   # Go to comparison mode
            
    #         # Get Comparison Operator
    #         elif readMode == SearchExp.ReadMode.Comparison: 
    #             if s_lt==EOL or s_lt not in SearchExp.Term.CmpOp.LT_OF_COMPARISON:
    #                 compareOp:str = search_string[track_pt:op_end] # TODO: Use Enum or class?
    #                 currChain.searchExp.compareOp = compareOp

    #                 if includeTypeHint:
    #                     typeHint.append([track_pt, op_end])
    #                 lt_pt = skipSpaces(search_string, lt_pt)
    #                 changeMode(SearchExp.ReadMode.Pre_Value)

    #         # Get value
    #         elif readMode == SearchExp.ReadMode.Value: # Value 
    #             if s_lt==EOL or s_lt in SearchExp.Term.LogicOp.ALL:
    #                 currChain.searchExp.value = search_string[track_pt:str_end]

    #                 if includeTypeHint:
    #                     typeHint.append([track_pt, str_end])
    #                 changeMode(SearchExp.ReadMode.Logical)

    #         # Logical operator
    #         elif readMode == SearchExp.ReadMode.Logical: 
    #             if s_lt==EOL or s_lt not in SearchExp.Term.LogicOp.ALL:
    #                 logicOp = search_string[track_pt:op_end]
                    
    #                 if currChain.isEmpty:
    #                     currChain.obj = logicOp
    #                 else:
    #                     currChain = currChain.link(SearchExp.Chain.CreateLogicOp(logicOp))
                    
    #                 if includeTypeHint:
    #                     typeHint.append([track_pt, op_end])

    #                 lt_pt = skipSpaces(search_string, lt_pt)
    #                 changeMode(SearchExp.ReadMode.Pre_Prop)

    #         if s_lt == SearchExp.Term.ParseOp.SPACE:
    #             spaceOffset += 1
    #         else:
    #             spaceOffset = 0

    #         if s_lt==EOL:
    #             break # defer logic will cause infinite loop otherwise
                    
    #         if deferLetterMovement: # Defer movement pointer for 1 frame
    #             deferLetterMovement = False
    #         else:
    #             lt_pt += 1 # Advance

    #     return startChain, typeHint