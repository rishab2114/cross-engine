"""Explicit symbolic role mappings. Never evaluate arbitrary strings from papers."""
import json
from sympy import symbols, simplify


def compare(lhs,rhs,roles,source_conditions,target_conditions):
    if set(roles)!=rhs.free_symbols or set(roles.values())!=lhs.free_symbols or len(set(roles.values()))!=len(roles):
        return 'unresolved'
    if simplify(lhs-rhs.xreplace(roles))!=0:
        return 'distinct form'
    if not source_conditions or not target_conditions:
        return 'unresolved'
    if source_conditions!=target_conditions:
        return 'same form, conditions differ'
    return 'same form under supplied roles'


if __name__=='__main__':
    x,r,k,y,b,m = symbols('x r k y b m',positive=True)
    growth = r*x*(1-x/k)
    adoption = b*y*(m-y)/m
    roles = {y:x,b:r,m:k}
    conditions = {'continuous time','fixed ceiling','closed population'}
    cases = [
        ('rearranged',adoption,roles,conditions,'same form under supplied roles'),
        ('variable ceiling',adoption,roles,{'changing ceiling'},'same form, conditions differ'),
        ('sign',-adoption,roles,conditions,'distinct form'),
        ('wrong roles',adoption,{y:k,b:r,m:x},conditions,'distinct form'),
        ('missing role',adoption,{y:x},conditions,'unresolved'),
        ('unknown scope',adoption,roles,set(),'unresolved')]
    result = {}
    for name,expr,mapping,scope,expected in cases:
        result[name] = compare(growth,expr,mapping,conditions,scope)
        assert result[name]==expected
    print(json.dumps(result,indent=2))
