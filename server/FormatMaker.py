import datetime

class formatMaker:
    @staticmethod
    def dateFormatMaker(iso_string: str) -> str:
        try:
            date = datetime.datetime.fromisoformat(iso_string)
            now = datetime.datetime.utcnow()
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
                return f"{days // 7}w"
            elif days < 365:
                return f"{days // 30}m"
            else:
                return f"{days // 365}y"
        except:
            return "Unknown"

    @staticmethod
    def countFormat(num: int) -> str:
        if num >= 1_000_000:
            return f"{num / 1_000_000:.1f}M"
        elif num >= 1_000:
            return f"{num / 1_000:.1f}K"
        return str(num)
