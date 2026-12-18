"""Integer cents, exact rational allocation, and review-only node results."""
from dataclasses import dataclass, asdict
from fractions import Fraction
import re
from copy import deepcopy

class InputError(ValueError):
    pass

class Unsupported(InputError):
    pass

def cents(value, *, signed=False):
    if type(value) is not str or not re.fullmatch(r'-?\d{1,12}(?:\.\d{1,2})?', value):
        raise InputError('Expected bounded decimal USD string, not float, bool, null or inferred zero')
    sign = -1 if value.startswith('-') else 1
    whole, _, fraction = value.lstrip('-').partition('.')
    result = sign * (int(whole)*100 + int(fraction.ljust(2,'0') or '0'))
    if result < 0 and not signed:
        raise InputError('Negative amount is not allowed for this input')
    return result

def usd(value):
    if type(value) is not int:
        raise InputError('Expected integer cents')
    return ('-' if value < 0 else '') + f'{abs(value)//100}.{abs(value)%100:02d}'

def round_fraction(value):
    value = Fraction(value)
    sign = -1 if value < 0 else 1
    value = abs(value)
    return sign * ((2*value.numerator+value.denominator)//(2*value.denominator))

def amount_at_rate(amount, rate):
    return round_fraction(Fraction(amount)*Fraction(rate))

def allocate(total, weights):
    """Largest remainder; tie by stable owner ID; same rule for loss allocations."""
    if type(total) is not int or not isinstance(weights,dict) or not weights:
        raise InputError('Invalid allocation inputs')
    if any(type(k) is not str or not k or type(v) is not int or v < 0 for k,v in weights.items()):
        raise InputError('Weights must be nonnegative exact integers with stable IDs')
    denominator = sum(weights.values())
    if denominator <= 0:
        raise InputError('Zero allocation weight')
    raw = {k:Fraction(abs(total)*v,denominator) for k,v in weights.items()}
    out = {k:v.numerator//v.denominator for k,v in raw.items()}
    left = abs(total)-sum(out.values())
    order = sorted(raw,key=lambda k:(-(raw[k]-out[k]),k))
    for k in order[:left]:
        out[k]+=1
    return {k:out[k]*(-1 if total<0 else 1) for k in sorted(out)}

def require_true(value, label):
    if value is not True:
        raise Unsupported(label+' requires explicit confirmation')

def require_year(year, allowed=(2024,2025)):
    if type(year) is not int or year not in allowed:
        raise Unsupported('No admitted rule package for requested year')

def shape(value, keys):
    if not isinstance(value,dict) or set(value)!=set(keys):
        raise InputError('Missing or unknown input fields: '+repr(sorted(set(keys)^set(value if isinstance(value,dict) else []))))

@dataclass(frozen=True)
class Diagnostic:
    code: str
    severity: str
    input_path: str
    message: str


def node_result(node, year, outputs, inputs, source, diagnostics=()):
    """Never claim completed preparation or filing; binding belongs to production graph."""
    return {'schema':'taxora/offline-node/1','node':node,'tax_year':year,
            'outputs':deepcopy(outputs),'trace':{'inputs':deepcopy(inputs),'authority':source},
            'diagnostics':[asdict(d) for d in diagnostics],
            'can_finalize':False,'can_efile':False,'scope':'partial_review_only'}
