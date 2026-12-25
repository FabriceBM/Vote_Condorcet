"""Download the real ballots used by real_ballots.py, at a pinned version, and check them.

Source: PrefLib (Mattei and Walsh, 2013), dataset 00002 "Debian Project Data": the ballots of seven Debian
Project Leader elections (2002, 2003, 2005, 2006, 2007, 2010, 2012) and of the Debian logo vote. They are
taken from the PrefLib-Data repository on GitHub at a fixed commit, since www.preflib.org itself may be out
of reach. The files are licensed under the GNU GPL v3 (the repository's LICENSE, kept with them) and are not
committed here: run this script to get them. Register: data/README.md; checks: data/checks.md.

The download is untrusted data: it goes into a new, empty directory, is never executed, and its files are
compared byte for byte (SHA-256) with the hashes pinned below before anything reads them.

Run from the repository root:
    python3 simulations/python/fetch_data.py           # download (if needed) and check
    python3 simulations/python/fetch_data.py --check   # check the files already downloaded
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

REPO = "https://github.com/PrefLib/PrefLib-Data"
COMMIT = "03f5a88df70668ea0ab30062562fd57bf721d360"       # 27 Oct. 2026
FOLDER = "datasets/00002 - debian"
DEST = os.path.join("data", "raw", f"preflib-00002-debian-{COMMIT[:7]}")

# SHA-256 of every file at COMMIT (ballots: .soi as cast, .toc with the unranked options tied at the bottom)
SHA256 = {
    "00002-00000001.soi": "11cbab2047f8d7327aa5cbe67ee10dfd72f0b51f4943626072cc5336462e841c",
    "00002-00000002.soi": "b4371742f4b08211ced0b3dcf9ade65f8fff5deb99cba3eae70dc327744dfcd5",
    "00002-00000003.soi": "ae8a83528355612b2b7fafecde345144e25099dd238805c3b16af6974cfd5a28",
    "00002-00000004.soi": "6d8c11516423ff165d9cd75157fd3a847efda1d0d5bdefb66be49be061117092",
    "00002-00000005.soi": "bf34fdd546e3293eff19552894e5f266a706df6d3fa6c12e5613ea7203e4cdd6",
    "00002-00000006.soi": "7f63ad502229ca57a2133d279fa524f3b7aa965d47c597341ff5e9ab61967309",
    "00002-00000007.soi": "e8d399be9fa2955a0bcaa18fd1148a6c4d41dfc71a734499ba68d707d5ecd808",
    "00002-00000008.soi": "21c6a44bc5e985600c3ac27a09706fde9a311ea9de4218b4d646c981810cce0c",
    "00002-00000001.toc": "282035283279ef315a3c227651cb29b946ef61f7d675e2fd075c8adf47f95985",
    "00002-00000002.toc": "47e26c52837a40ce042b84c728be1bda6163416883923b7c572f778906c66e82",
    "00002-00000003.toc": "5ffacb48e6a7bbc5bfc49479994e1631b73d361442b196a71ea71965a4e47724",
    "00002-00000004.toc": "a492547114e21297e686a4479338a4adf65cb9eec406a24d4009bc8d4beb26bd",
    "00002-00000005.toc": "6f7e648551bdd114490cc7387ce41fda96bb369b9ac49c1b6bebd38ff4480221",
    "00002-00000006.toc": "a3cd2f336433ad0ee040ba2168f17bb0eea04b3163cc69e26ef6b5f744cacbb9",
    "00002-00000007.toc": "9100b79c59e1b73b00b068913edde645bee8ca2ffa7abca2a97cbbaa4f1a6b00",
    "00002-00000008.toc": "baf46a293f925e2c6a6824af557c732bc2530f65ca45d99baf2a209165ef0a43",
    "metadata.csv":       "47b7934a25452da7e27659b808780aefb80dfe47ad951ff5bb16f9aaafba7cbd",
    "info.txt":           "3fef6f1f0ad9a3d27b24ed2f17f854d59c04131424cdf20b5c38921274c70e61",
    "LICENSE":            "3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986",
}


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def check(dest=DEST, verbose=True):
    """Every pinned file is present and has its pinned hash."""
    bad = [f for f, h in SHA256.items()
           if not os.path.isfile(os.path.join(dest, f)) or sha256(os.path.join(dest, f)) != h]
    if verbose:
        print(f"  {len(SHA256) - len(bad)} of {len(SHA256)} files match their SHA-256 in {dest}"
              + (f"; mismatched or missing: {', '.join(bad)}" if bad else ""))
    return not bad


def fetch():
    if os.path.isdir(DEST) and check(verbose=False):
        print(f"  already downloaded and checked: {DEST}")
        return True
    work = tempfile.mkdtemp(prefix="preflib-")          # a new, empty directory for the untrusted download
    clone = os.path.join(work, "PrefLib-Data")
    git = ["git", "-c", "core.autocrlf=false", "-c", "advice.detachedHead=false"]
    try:
        subprocess.run(git + ["clone", "--quiet", "--filter=blob:none", "--no-checkout", "--sparse", REPO, clone],
                       check=True)
        subprocess.run(git + ["-C", clone, "sparse-checkout", "set", "--no-cone", f"/{FOLDER}/*", "/LICENSE"],
                       check=True)
        subprocess.run(git + ["-C", clone, "checkout", "--quiet", COMMIT], check=True)
        os.makedirs(DEST, exist_ok=True)
        for f in SHA256:
            src = os.path.join(clone, "LICENSE" if f == "LICENSE" else os.path.join(FOLDER, f))
            shutil.copyfile(src, os.path.join(DEST, f))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return check()


if __name__ == "__main__":
    ok = check() if "--check" in sys.argv else fetch()
    sys.exit(0 if ok else 1)
