"""Development fixtures for typed, already extracted quantities. No text inference."""
from dataclasses import dataclass, replace
from decimal import Decimal

SCALE = {'mg': ('mass', '0.001'), 'g': ('mass', '1'), '%': ('relative','0.01'),
         'pp': ('absolute change','0.01'), '1': ('coefficient','1')}


@dataclass(frozen=True)
class Quantity:
    value: str
    unit: str
    estimand: str
    population: str
    condition: str
    denominator: str
    interval: tuple[str, str] | None = None

    def canonical(self):
        dimension, scale = SCALE[self.unit]
        values = [Decimal(x)*Decimal(scale) for x in (self.value, *(self.interval or ()))]
        if not all(x.is_finite() for x in values):
            raise ValueError('nonfinite')
        if self.interval and not values[1] <= values[0] <= values[2]:
            raise ValueError('invalid bounds')
        return (dimension, self.estimand, self.population, self.condition, self.denominator, values)


def compare(a,b):
    if any(not x.strip() for q in (a,b) for x in
           (q.estimand, q.population, q.condition, q.denominator)) or any(q.unit not in SCALE for q in (a,b)):
        return 'unresolved'
    return 'equal' if a.canonical() == b.canonical() else 'different'


if __name__ == '__main__':
    mass = Quantity('5','mg','mean mass','batch A','dry','sample',('4','6'))
    beta = Quantity('.2','1','slope','cities','weekday','hour')
    percent = replace(beta, unit='%', value='5')
    for name, q, change, expected in [
        ('conversion',mass,dict(value='.005',unit='g',interval=('.004','.006')),'equal'),
        ('scale',mass,dict(unit='g'),'different'),
        ('bounds',mass,dict(interval=('3','7')),'different'),
        ('population',mass,dict(population='batch B'),'different'),
        ('condition',mass,dict(condition='wet'),'different'),
        ('sign',beta,dict(value='-.2'),'different'),
        ('estimand',beta,dict(estimand='correlation'),'different'),
        ('denominator',beta,dict(denominator='day'),'different'),
        ('percentage points',percent,dict(unit='pp'),'different'),
        ('missing',beta,dict(condition=''),'unresolved'),
        ('unsupported',mass,dict(unit='oz'),'unresolved')]:
        result = compare(q,replace(q,**change))
        assert result == expected
        print(name, result)
