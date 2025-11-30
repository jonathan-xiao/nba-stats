from schedule import get_schedule


def main():
    for g in get_schedule():
        print(f"{g['away']} {g['away_score']} @ {g['home']} {g['home_score']} — {g['status']}")


if __name__ == '__main__':
    main()