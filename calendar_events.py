import os
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

import outcome_tracker

SCOPES = ['https://www.googleapis.com/auth/calendar']


def get_credentials():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            flow.authorization_url(access_type='offline', prompt='consent')
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return creds


def create_calendar_service():
    creds = get_credentials()
    return build('calendar', 'v3', credentials=creds)


def _to_iso(date_str, time_str):
    dt = datetime.strptime(f"{date_str}T{time_str}:00", "%Y-%m-%dT%H:%M:%S")
    return dt.isoformat()


def check_availability(date_str, start_time, end_time):
    service = create_calendar_service()
    start_iso = _to_iso(date_str, start_time)
    end_iso = _to_iso(date_str, end_time)
    events_result = service.events().list(
        calendarId='primary',
        timeMin=start_iso,
        timeMax=end_iso,
        singleEvents=True,
        orderBy='startTime'
    ).execute()
    events = events_result.get('items', [])
    return len(events) == 0


def find_next_available_slot(date_str, start_time, duration_minutes=60, max_search_days=7):
    current_date = datetime.strptime(date_str, "%Y-%m-%d")
    current_time = datetime.strptime(start_time, "%H:%M")
    slot_duration = timedelta(minutes=duration_minutes)
    for _ in range(max_search_days * 48):
        candidate_start = current_time
        candidate_end = candidate_start + slot_duration
        if candidate_end.hour > 22:
            current_date += timedelta(days=1)
            current_time = datetime.strptime("08:00", "%H:%M")
            continue
        date_str_c = current_date.strftime("%Y-%m-%d")
        start_str = candidate_start.strftime("%H:%M")
        end_str = candidate_end.strftime("%H:%M")
        if check_availability(date_str_c, start_str, end_str):
            return (date_str_c, start_str, end_str)
        current_time += timedelta(minutes=30)
    return None


@outcome_tracker.tracked("calendar/create_event")
def create_event(title, date, start_time, end_time, description="", reminder_minutes=30):
    try:
        service = create_calendar_service()
        timezone = 'Africa/Kampala'
        event = {
            'summary': title,
            'description': description,
            'start': {'dateTime': f"{date}T{start_time}:00", 'timeZone': timezone},
            'end': {'dateTime': f"{date}T{end_time}:00", 'timeZone': timezone},
            'reminders': {'useDefault': False, 'overrides': [{'method': 'popup', 'minutes': reminder_minutes}]},
        }
        event = service.events().insert(calendarId='primary', body=event).execute()
        return event.get('htmlLink')
    except Exception as e:
        return f"Failed: {e}"


def get_upcoming_events(days=7):
    try:
        service = create_calendar_service()
        now = datetime.utcnow().isoformat() + 'Z'
        end = (datetime.utcnow() + timedelta(days=days)).isoformat() + 'Z'
        events_result = service.events().list(
            calendarId='primary', timeMin=now, timeMax=end,
            singleEvents=True, orderBy='startTime'
        ).execute()
        events = events_result.get('items', [])
        simplified = []
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            simplified.append({
                'id': event['id'],
                'title': event['summary'],
                'start': start,
                'end': event['end'].get('dateTime', event['end'].get('date'))
            })
        return simplified, f"{len(simplified)} upcoming events."
    except Exception as e:
        return [], f"Error: {e}"


def delete_event(event_id):
    try:
        service = create_calendar_service()
        service.events().delete(calendarId='primary', eventId=event_id).execute()
        return "Event deleted."
    except Exception as e:
        return f"Error: {e}"


def schedule_study_session(subject, date, start_time, duration_hours=2):
    end_time = (datetime.strptime(start_time, "%H:%M") + timedelta(hours=duration_hours)).strftime("%H:%M")
    return create_event(f"Study: {subject}", date, start_time, end_time)


def get_year_countdown():
    now = datetime.now()
    end_of_year = datetime(now.year, 12, 31, 23, 59, 59)
    days_left = (end_of_year - now).days
    return {"days_left": days_left, "target_date": end_of_year.strftime("%Y-%m-%d")}