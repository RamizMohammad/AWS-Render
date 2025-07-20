import datetime

class formatMaker:
    @staticmethod
    def dateFormatMaker(date_input) -> str:
        try:
            # If already a datetime object, use it directly
            if isinstance(date_input, datetime.datetime):
                date = date_input
            else:
                iso_string = str(date_input)
                # Handle trailing Z (UTC indicator)
                if iso_string.endswith("Z"):
                    iso_string = iso_string.replace("Z", "+00:00")
                # Convert to datetime object
                date = datetime.datetime.fromisoformat(iso_string)

            # Ensure timezone-aware UTC comparison
            if date.tzinfo is None:
                date = date.replace(tzinfo=datetime.timezone.utc)
            now = datetime.datetime.utcnow().replace(tzinfo=datetime.timezone.utc)
            delta = now - date

            seconds = delta.total_seconds()
            minutes = seconds // 60
            hours = minutes // 60
            days = delta.days

            if seconds < 60:
                return "Just now"
            elif minutes < 60:
                return f"{int(minutes)} min ago"
            elif hours < 24:
                return f"{int(hours)} hr ago"
            elif days == 0:
                return "Today"
            elif days == 1:
                return "Yesterday"
            elif days < 7:
                return date.strftime("%A")
            elif days < 30:
                return f"{days // 7}week ago"
            elif days < 365:
                return f"{days // 30}month ago"
            else:
                return f"{days // 365}year ago"
        except Exception:
            return "Unknown"

    @staticmethod
    def countFormat(num: int) -> str:
        if num >= 1_000_000:
            return f"{num / 1_000_000:.1f}M"
        elif num >= 1_000:
            return f"{num / 1_000:.1f}K"
        return str(num)