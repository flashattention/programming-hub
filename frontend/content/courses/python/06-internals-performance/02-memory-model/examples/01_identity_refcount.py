"""예제 1: 정체성·참조 카운트·인터닝"""

import sys


a = [1, 2, 3]
b = a
c = [1, 2, 3]
print("a is b:", a is b)
print("a is c:", a is c)
print("a == c:", a == c)
print("ids:", id(a), id(b), id(c))

print("refcount a:", sys.getrefcount(a))
alias = a
print("after alias:", sys.getrefcount(a))
del alias
print("after del:", sys.getrefcount(a))

small1, small2 = 256, 256
big1, big2 = 1000, 1000
print("small is:", small1 is small2)
print("big is:", big1 is big2, "big ==", big1 == big2)

s1 = "hello"
s2 = "hello"
print("str is:", s1 is s2, "str ==", s1 == s2)

print("None is None:", None is None)
