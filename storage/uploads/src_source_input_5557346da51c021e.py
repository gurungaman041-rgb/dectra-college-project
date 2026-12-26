# Renamed implementation
def compute_rolling_avg(series, win):
    output = []
    for i in range(len(series) - win + 1):
        chunk = series[i:i + win]
        output.append(sum(chunk) / win)
    return output