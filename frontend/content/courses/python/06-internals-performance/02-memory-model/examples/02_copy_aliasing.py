"""예제 2: 별칭, 얕은 복사, 깊은 복사"""

import copy


original = [[1, 2], [3, 4]]
shallow = copy.copy(original)
deep = copy.deepcopy(original)

shallow[0].append(99)
print("original after shallow:", original)
print("shallow:", shallow)
print("deep:", deep)

nested = {"items": [{"sku": "P-100"}]}
copy1 = copy.deepcopy(nested)
copy1["items"][0]["sku"] = "P-200"
print("nested:", nested)
print("copy1:", copy1)

shared_inner = [1, 2]
pair = [shared_inner, shared_inner]
pair_copy = copy.deepcopy(pair)
print("shared identity original:", pair[0] is pair[1])
print("shared identity copy:", pair_copy[0] is pair_copy[1])
print("copy independent:", pair_copy[0] is not shared_inner)


def bad_default(item, basket=[]):
    basket.append(item)
    return basket


def good_default(item, basket=None):
    if basket is None:
        basket = []
    basket.append(item)
    return basket


print("bad:", bad_default("a"), bad_default("b"))
print("good:", good_default("a"), good_default("b"))
