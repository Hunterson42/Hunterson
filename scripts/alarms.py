"""
The key alarm and the figure alarm (decision D55(a), 23 November 2026).

On 16 November 2026 the OpenRouter key reached its own monthly spending limit,
every purchase in the window was refused, and no price was published. Nothing
warned beforehand, and the probe alarm stayed quiet, since it checked only
that a page had been built. These two checks close both gaps.

    python3 scripts/alarms.py key
        Reads the OpenRouter key's own spending limit, and, where a management
        key is set, the account's credit balance. Run each morning by
        scripts/runner.py after the census, which pings the key alarm with the
        result; or by hand, with `python3 scripts/runner.py key`.

        It fails when:
        - the key cannot be read;
        - what is left under the key's limit is less than a week's spend at this
          month's rate, and never less than $4;
        - the key expires within 14 days;
        - the credit balance is under $10, when a management key lets it be read.

        The balance needs a management key (OpenRouter answers 403 to any
        other), which can create and delete keys. So it is read only if
        OPENROUTER_MANAGEMENT_KEY is set in keys.env; otherwise the report says
        it was not read, and the alarm does not fail for that.

    python3 scripts/alarms.py figure [--day YYYY-MM-DD]
        Whether the day's reference assessment published a figure. Run by the
        Publish workflow before it pings the probe alarm: a day with a page but
        no figure now fails the alarm at once, with the reason.

Exit codes: 0 all clear, 3 alarm, 4 nothing to judge yet (no assessment for
the day), 1 the key could not be read. The report goes to standard output; it
never contains a key or an alarm address.

Uses only the Python standard library.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys
import urllib.error
import urllib.request

OPENROUTER = os.environ.get("OPENROUTER_BASE", "https://openrouter.ai/api/v1").rstrip("/")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MIN_HEADROOM = 4.0        # dollars: never warn later than this much left under the key's limit
MIN_BALANCE = 10.0        # dollars of credit
EXPIRY_WARNING_DAYS = 14

CLEAR, ALARM, UNREAD, NOTHING_YET = 0, 3, 1, 4


def utc_now():
    fixed = os.environ.get("ALARMS_NOW")          # for the tests only
    if fixed:
        return dt.datetime.fromisoformat(fixed).replace(tzinfo=dt.timezone.utc)
    return dt.datetime.now(dt.timezone.utc)


def get_json(path, key, timeout=20):
    req = urllib.request.Request(f"{OPENROUTER}{path}", headers={
        "Authorization": f"Bearer {key}", "User-Agent": "hunterson-alarms/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def money(x):
    return f"${x:,.2f}"


def week_of_spend(usage_monthly, now):
    """A week's spend at this month's rate so far: the month's usage per day elapsed, times seven."""
    days = now.day - 1 + (now.hour * 60 + now.minute) / 1440
    days = max(days, 1.0)          # in the first day of a month the rate says little; count it as one day
    return 7 * float(usage_monthly or 0) / days


def judge_key(key, credits, now):
    """(alarm, lines) from the key's own record and, if read, the account's credits.

    key: the "data" object of GET /key. credits: the "data" object of GET /credits, or None."""
    lines, alarm = [], False
    limit = key.get("limit")
    remaining = key.get("limit_remaining")
    monthly = float(key.get("usage_monthly") or 0)
    week = week_of_spend(monthly, now)
    headroom = max(MIN_HEADROOM, week)
    label = key.get("label") or "the key"
    lines.append(f"Key {label}: {money(monthly)} spent this month to {now:%d %B %H:%M} UTC, "
                 f"{money(float(key.get('usage_daily') or 0))} today; a week at this month's rate is {money(week)}.")
    if limit is None:
        lines.append("It has no spending limit of its own, so only the credit balance can stop it.")
    else:
        reset = key.get("limit_reset") or "no reset"
        left = float(remaining if remaining is not None else limit - monthly)
        lines.append(f"Limit {money(float(limit))} ({reset}); {money(left)} left.")
        if left < headroom:
            alarm = True
            lines.append(f"ALARM: less than a week's spend is left under the key's limit (warns below {money(headroom)}). "
                         "Raise the limit on OpenRouter's Keys page before the next window, or the purchases stop "
                         "as they did on 16 November.")
        days_left = (dt.date(now.year + now.month // 12, now.month % 12 + 1, 1) - now.date()).days
        if reset == "monthly" and monthly and days_left:
            projected = monthly + week / 7 * days_left
            lines.append(f"At this rate the month ends near {money(projected)}.")
    expires = key.get("expires_at")
    if expires:
        try:
            when = dt.datetime.fromisoformat(expires.replace("Z", "+00:00"))
            if when - now < dt.timedelta(days=EXPIRY_WARNING_DAYS):
                alarm = True
                lines.append(f"ALARM: the key expires on {when:%d %B %Y}. Make a new one and put it in keys.env.")
        except ValueError:
            lines.append(f"The key's expiry could not be read: {expires!r}.")
    if credits is None:
        lines.append("Credit balance not read: OpenRouter gives it only to a management key, "
                     "and OPENROUTER_MANAGEMENT_KEY is not set.")
    else:
        balance = float(credits.get("total_credits") or 0) - float(credits.get("total_usage") or 0)
        lines.append(f"Credit balance {money(balance)}.")
        if balance < MIN_BALANCE:
            alarm = True
            lines.append(f"ALARM: the credit balance is under {money(MIN_BALANCE)}. Top it up on OpenRouter's "
                         "Credits page, or check that the automatic top-up still works.")
    return alarm, lines


def check_key(env=None, now=None):
    env = os.environ if env is None else env
    now = now or utc_now()
    key = env.get("OPENROUTER_API_KEY")
    if not key:
        return UNREAD, ["ALARM: OPENROUTER_API_KEY is not set, so the key cannot be read."]
    try:
        data = get_json("/key", key).get("data") or {}
    except urllib.error.HTTPError as e:
        return UNREAD, [f"ALARM: OpenRouter refused to read the key: HTTP {e.code}. "
                        "If 401, the key in keys.env no longer works."]
    except Exception as e:
        return UNREAD, [f"ALARM: the key could not be read: {type(e).__name__}."]
    credits, note = None, None
    management = env.get("OPENROUTER_MANAGEMENT_KEY")
    if management:
        try:
            credits = get_json("/credits", management).get("data") or {}
        except urllib.error.HTTPError as e:
            note = f"ALARM: the credit balance could not be read: HTTP {e.code}."
        except Exception as e:
            note = f"ALARM: the credit balance could not be read: {type(e).__name__}."
    alarm, lines = judge_key(data, credits, now)
    if note:
        lines = [ln for ln in lines if not ln.startswith("Credit balance not read")] + [note]
        alarm = True
    return (ALARM if alarm else CLEAR), lines


def check_figure(day, root=ROOT):
    """Whether the day's reference assessment published a figure."""
    folder = os.path.join(root, "data", "assessments", day)
    files = sorted(glob.glob(os.path.join(folder, "*.json")))
    if not files:
        return NOTHING_YET, [f"No assessment for {day} yet."]
    refs = []
    for path in files:
        with open(path) as f:
            rec = json.load(f)
        if rec.get("reference"):
            refs.append(rec)
    if len(refs) != 1:
        return ALARM, [f"ALARM: {len(refs)} assessments for {day} are marked as the reference, not one."]
    rec = refs[0]
    name = rec.get("name") or rec.get("checkpoint")
    if rec.get("status") == "published":
        return CLEAR, [f"{day}: {name} published, from {rec.get('contributors')} of {rec.get('panel')}."]
    return ALARM, [f"ALARM: no price published for {day}. {name}: {rec.get('status')}, "
                   f"{rec.get('reason') or 'no reason given'}."]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="what", required=True)
    sub.add_parser("key")
    fig = sub.add_parser("figure")
    fig.add_argument("--day", default=None)
    args = ap.parse_args(argv)
    if args.what == "key":
        code, lines = check_key()
    else:
        code, lines = check_figure(args.day or utc_now().strftime("%Y-%m-%d"))
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
