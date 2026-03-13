from crypto_playground.services.scheduler import build_scheduler


def main():
    scheduler = build_scheduler()
    scheduler.start()


if __name__ == "__main__":
    main()
