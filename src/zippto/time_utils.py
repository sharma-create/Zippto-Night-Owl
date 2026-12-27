def hour_band(hour):
    """Classify an hour into the project's four business hour bands."""
    if 0 <= hour < 4:
        return "00-04 Night"
    elif 4 <= hour < 6:
        return "04-06 Early Morning"
    elif 6 <= hour < 22:
        return "06-22 Day"
    return "22-24 Late Night"