with _check_cases.case("字典序"):
    assert group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]) == [["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]
    assert group_anagrams(["a"]) == [["a"]]

with _check_cases.case("重复单词和字母"):
    assert group_anagrams(["aa", "", "a", "aa"]) == [[""], ["a"], ["aa", "aa"]], "要区分字母个数，也要保留重复单词。"
