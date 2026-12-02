#!/usr/bin/env python3
"""
Philspel 本地评分器（复刻版）

原版 CS61C Su20 Proj1 用 Gradescope 上的隐藏测试评分，需要选课才能提交。
这个脚本按 spec 复刻：
  - 基础分 80：单词长度 <= 60 的各种情况
  - 长单词 20：输入/字典里出现任意长的单词
  - 内存检查（不计分，单独报告）：用 AddressSanitizer 重新编译，跑全部测试
期望输出由一个独立的 Python 参考实现生成，所以和你的 C 代码互不依赖。

用法（在 proj1 目录下）：
    python3 grader/grade.py            # 跑全部
    python3 grader/grade.py -v         # 失败时显示详细 diff
    python3 grader/grade.py -k long    # 只跑名字里含 long 的测试
    python3 grader/grade.py --seed 7   # 换一组随机测试
"""
import argparse, os, random, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
SOURCES = ["philspel.c", "hashtable.c"]
HEADERS = ["philspel.h", "hashtable.h"]
TIMEOUT = 10

# ---------- 参考实现 ----------
WORD_RE = re.compile(rb"([A-Za-z]+)")

def reference(dict_bytes, inp):
    words = set(dict_bytes.split())          # 和 C 的 isspace 切分一致
    out = bytearray()
    for i, part in enumerate(WORD_RE.split(inp)):
        out += part
        if i % 2 == 1:                        # 奇数下标是单词
            w = part
            ok = (w in words or
                  w[:1] + w[1:].lower() in words or
                  w.lower() in words)
            if not ok:
                out += b" [sic]"
    return bytes(out)

# ---------- 测试用例 ----------
def rand_word(rng, lo=1, hi=10, alphabet=b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    return bytes(rng.choice(alphabet) for _ in range(rng.randint(lo, hi)))

def rand_sep(rng):
    pool = [b" ", b"  ", b"\n", b"\t", b",", b". ", b"!", b"123", b"-", b"$", b"\r\n", b"'", b"()"]
    return b"".join(rng.choice(pool) for _ in range(rng.randint(1, 3)))

def fuzz_case(rng, n_dict, n_words, maxlen):
    vocab = [rand_word(rng, 1, maxlen) for _ in range(n_dict)]
    d = b"\n".join(vocab) + b"\n"
    parts = []
    for _ in range(n_words):
        r = rng.random()
        if r < 0.5:
            w = rng.choice(vocab)
            # 随机改大小写，制造三种变体
            m = rng.random()
            if m < 0.3: w = w.upper()
            elif m < 0.5: w = w[:1].upper() + w[1:]
        else:
            w = rand_word(rng, 1, maxlen)
        parts.append(w)
        parts.append(rand_sep(rng))
    if rng.random() < 0.5:
        parts.pop()                           # 一半概率不以分隔符结尾
    return d, b"".join(parts)

def read(name):
    with open(os.path.join(PROJ, name), "rb") as f:
        return f.read()

def build_cases(seed):
    rng = random.Random(seed)
    C = []   # (category, name, dict_bytes or None, input_bytes)
    def add(cat, name, d, inp): C.append((cat, name, d, inp))

    # ---- 基础 80 ----
    try:
        add("basic", "sample", read("sampleDictionary"), read("sampleInput"))
    except FileNotFoundError:
        pass
    add("basic", "empty_input", b"hello\n", b"")
    add("basic", "no_trailing_newline", b"end\n", b"the end")
    add("basic", "only_non_alpha", b"a\n", b"1234 5678\n!!! ??? ...\n")
    add("basic", "long_punctuation_run", b"ok\n", b"ok " + b"1234567890!@#$%^&*()" * 20 + b" ok\n")
    add("basic", "three_variants",
        b"Hello\nworld\nNASA\niPhone\nUSA\n",
        b"Hello hello HELLO hELLO world World WORLD wORLD NASA nasa Nasa "
        b"iPhone iphone IPHONE Iphone USA usa Usa\n")
    add("basic", "variant_first_letter_kept",
        b"Weaver\nnick\n", b"weaver Weaver WEAVER wEAVER nick Nick NICK nICK\n")
    add("basic", "letters_split_by_digits", b"abc\ndef\n", b"abc123def abc_def abc-xyz 9abc9\n")
    add("basic", "whitespace_preserved", b"a\n", b"a  a\t\ta\r\na\n\n\na   \n")
    add("basic", "single_letters", b"a\nI\n", b"a A i I b B\n")
    add("basic", "non_ascii_bytes", b"caf\nna\nve\n", "café naïve 中文 ok\n".encode())
    add("basic", "empty_dictionary", b"", b"every word is wrong.\n")
    add("basic", "dict_blank_lines", b"\n\nalpha\n\n\nbeta\n", b"alpha beta gamma\n")
    add("basic", "dict_no_trailing_newline", b"first\nlast", b"first last\n")
    add("basic", "exactly_60_letters", b"x" * 60 + b"\n", b"x" * 60 + b" " + b"y" * 60 + b"\n")
    for i in range(5):
        d, inp = fuzz_case(rng, 200, 400, 12)
        add("basic", f"fuzz_short_{i}", d, inp)
    # 大字典：性能 + 哈希表正确性
    big = [rand_word(rng, 3, 14) for _ in range(60000)]
    bigd = b"\n".join(big) + b"\n"
    text = b" ".join(rng.choice(big) if rng.random() < .7 else rand_word(rng, 3, 14) for _ in range(20000))
    add("basic", "big_dictionary_60k", bigd, text + b"\n")
    add("basic", "missing_dictionary", None, b"hello\n")

    # ---- 长单词 20 ----
    add("long", "input_61_letters", b"a\n", b"q" * 61 + b"\n")
    add("long", "input_10k_letters_no_newline", b"a\n", b"z" * 10000)
    add("long", "input_long_word_in_dict", b"m" * 300 + b"\n", b"m" * 300 + b" " + b"M" * 300 + b"\n")
    add("long", "dict_long_word_not_split",
        b"k" * 120 + b"\n",
        b"k" * 120 + b" " + b"k" * 60 + b" " + b"k" * 61 + b"\n")   # 前缀不应被当成字典单词
    add("long", "dict_100k_word", b"w" * 100000 + b"\n", b"w" * 100000 + b"\n")
    add("long", "dict_long_word_at_eof", b"short\n" + b"e" * 500, b"e" * 500 + b" short\n")
    for i in range(3):
        d, inp = fuzz_case(rng, 100, 200, 300)
        add("long", f"fuzz_long_{i}", d, inp)
    return C

# ---------- 编译和运行 ----------
def compile_bin(workdir, out, extra):
    cmd = ["gcc", "-g", "-std=c99", "-Wall", *extra, "-o", out] + [os.path.join(workdir, s) for s in SOURCES]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode == 0, p.stderr

def run_case(binary, tmp, d, inp):
    if d is None:
        dict_path = os.path.join(tmp, "definitely_missing_dictionary.txt")
    else:
        dict_path = os.path.join(tmp, "dict.txt")
        with open(dict_path, "wb") as f:
            f.write(d)
    try:
        p = subprocess.run([binary, dict_path], input=inp, capture_output=True, timeout=TIMEOUT)
        return p.returncode, p.stdout, p.stderr, False
    except subprocess.TimeoutExpired:
        return None, b"", b"", True

def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))

def show(b, i, w=40):
    lo = max(0, i - w)
    return repr(b[lo:i + w])

def check(case, rc, out, err, timeout):
    cat, name, d, inp = case
    if timeout:
        return False, f"超时（>{TIMEOUT}s），可能死循环"
    if d is None:   # 字典不存在
        if rc not in (0, None) and rc > 0:
            return True, ""
        return False, f"字典不存在时应打印错误到 stderr 并 exit(1)，实际退出码 {rc}"
    if rc is not None and rc < 0:
        return False, f"程序被信号 {-rc} 杀死（{ {11:'SIGSEGV 段错误',6:'SIGABRT',8:'SIGFPE'}.get(-rc,'?') }）"
    exp = reference(d, inp)
    if out != exp:
        i = first_diff(out, exp)
        msg = f"输出不一致：第 {i} 个字节开始不同（期望长度 {len(exp)}，实际 {len(out)}）"
        return False, msg + f"\n        期望: {show(exp, i)}\n        实际: {show(out, i)}"
    if rc != 0:
        return False, f"输出正确但退出码是 {rc}（应为 0）"
    return True, ""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-v", action="store_true", help="失败时显示详情")
    ap.add_argument("-k", default="", help="只跑名字包含该字符串的测试")
    ap.add_argument("--seed", type=int, default=61)
    ap.add_argument("--no-asan", action="store_true")
    a = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="philspel_grade_")
    try:
        for f in SOURCES + HEADERS:
            shutil.copy(os.path.join(PROJ, f), tmp)
        binary = os.path.join(tmp, "philspel")
        ok, msg = compile_bin(tmp, binary, [])
        warns = msg.count("warning:")
        print("== 编译 ==")
        if not ok:
            print("❌ 编译失败，0 分\n" + msg)
            return 1
        print(f"✅ 编译成功，{warns} 个 warning" + ("" if warns == 0 else "（建议清零）"))
        if warns and a.v:
            print(msg)

        cases = [c for c in build_cases(a.seed) if a.k in c[1]]
        score = {"basic": [0, 0], "long": [0, 0]}
        print("\n== 功能测试 ==")
        for case in cases:
            rc, out, err, to = run_case(binary, tmp, case[2], case[3])
            passed, why = check(case, rc, out, err, to)
            score[case[0]][1] += 1
            score[case[0]][0] += passed
            mark = "✅" if passed else "❌"
            print(f"{mark} [{case[0]:5}] {case[1]}")
            if not passed:
                print("      " + (why if a.v else why.split("\n")[0]))

        total = 0.0
        print("\n== 得分 ==")
        for cat, full in (("basic", 80), ("long", 20)):
            p, n = score[cat]
            if n:
                s = full * p / n
                total += s
                print(f"  {cat:5}: {p}/{n} 通过 → {s:.1f}/{full}")
        print(f"  总分: {total:.1f}/100" + ("（-k 过滤后只是部分测试）" if a.k else ""))

        if not a.no_asan:
            print("\n== 内存检查（AddressSanitizer，不计分）==")
            asan = os.path.join(tmp, "philspel_asan")
            ok, msg = compile_bin(tmp, asan, ["-fsanitize=address", "-fno-omit-frame-pointer"])
            if not ok:
                print("  （本机 gcc 不支持 ASan，跳过）")
            else:
                bad = 0
                env_ok = True
                for case in cases:
                    if case[2] is None:
                        continue
                    rc, out, err, to = run_case(asan, tmp, case[2], case[3])
                    if b"AddressSanitizer" in err or b"LeakSanitizer" in err:
                        bad += 1
                        line = next((l for l in err.decode(errors="replace").splitlines()
                                     if "ERROR" in l or " #0 " in l or "SUMMARY" in l), "")
                        print(f"  ❌ {case[1]}: {line.strip()[:150]}")
                print("  ✅ 全部测试无内存错误" if bad == 0 else f"  共 {bad} 个测试有内存错误，用 -v 或手动跑 ASan 看完整报告")
            if shutil.which("valgrind"):
                print("  （也装了 valgrind，可以手动：valgrind -q --leak-check=full ./philspel sampleDictionary < sampleInput）")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    sys.exit(main())
