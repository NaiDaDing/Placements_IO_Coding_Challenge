# Placements_IO_Coding_Challenge

> WIP — full setup instructions coming.

## Seed the challenge data

Start PostgreSQL and apply the migrations before importing the supplied dataset:

```bash
docker compose up -d db
cd backend
python manage.py migrate
python manage.py seed_data
```

The command prints a summary of created, updated, and skipped counts per
object type when the import finishes.

The command imports the complete `data/placements_teaser_data.json` file and can
be run repeatedly without creating duplicates. Source campaign, line-item, booked,
and actual values are synchronized on subsequent runs. Existing invoice adjustments
are preserved so that rerunning the seed does not erase a finance user's edits.

Money values are parsed directly as decimals and rounded to two decimal places using
`ROUND_HALF_UP` before they are saved.
