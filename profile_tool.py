import argparse
from core.profile import ProfileStore

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set-name")
    args = ap.parse_args()

    store = ProfileStore()
    prof = store.load_or_create()

    if args.set_name:
        prof.display_name = args.set_name
        store.save(prof)
        print("saved:", prof.display_name)

if __name__ == "__main__":
    main()

# python3 chat_test/first_test/profile_tool.py --set-name "新しい名前"   <- これで表示名を変更できるよ