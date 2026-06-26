import pandas as pd
import numpy as np

def load_and_clean_data(file_path):
    """
    Loads Excel data, parses dates, deduplicates by (date, position),
    and normalizes song/artist casing.
    """
    df = pd.read_excel(file_path)
    df['date_parsed'] = pd.to_datetime(df['date'], format='%d-%m-%Y', errors='coerce')
    
    # Sort chronologically and by position
    df = df.sort_values(by=['date_parsed', 'position']).reset_index(drop=True)
    
    # Deduplicate: keeping first duplicate (e.g. for 2025-01-03)
    df_cleaned = df.drop_duplicates(subset=['date_parsed', 'position'], keep='first').copy()
    
    # Standardize song and artist columns to string and strip
    df_cleaned['song'] = df_cleaned['song'].astype(str).str.strip()
    df_cleaned['artist'] = df_cleaned['artist'].astype(str).str.strip()
    
    # Casing normalization (map each lowercased name to its most frequent original casing)
    song_lower = df_cleaned['song'].str.lower()
    most_freq_song = df_cleaned.groupby(song_lower)['song'].agg(lambda x: x.value_counts().index[0])
    df_cleaned['song_normalized'] = song_lower.map(most_freq_song)
    
    artist_lower = df_cleaned['artist'].str.lower()
    most_freq_artist = df_cleaned.groupby(artist_lower)['artist'].agg(lambda x: x.value_counts().index[0])
    df_cleaned['artist_normalized'] = artist_lower.map(most_freq_artist)
    
    return df_cleaned

def get_song_lifecycle_metrics(df_cleaned):
    """
    Computes song-level lifecycle statistics.
    """
    # Group by song + artist to distinguish tracks with the same name by different artists
    groups = df_cleaned.groupby(['song_normalized', 'artist_normalized'])
    
    song_metrics = []
    for (song, artist), group in groups:
        entry_date = group['date_parsed'].min()
        exit_date = group['date_parsed'].max()
        total_days = len(group)
        span_days = (exit_date - entry_date).days + 1
        
        # Peak Rank
        peak_idx = group['position'].idxmin()
        peak_row = group.loc[peak_idx]
        peak_position = peak_row['position']
        peak_date = peak_row['date_parsed']
        time_to_peak = (peak_date - entry_date).days
        
        # Static attributes
        is_explicit = bool(group['is_explicit'].iloc[0])
        album_type = str(group['album_type'].iloc[0])
        duration_ms = float(group['duration_ms'].mean())
        total_tracks = int(group['total_tracks'].mean())
        album_cover_url = str(group['album_cover_url'].iloc[0])
        
        # Final popularity in dataset (take last or mean)
        popularity = float(group['popularity'].mean())
        
        song_metrics.append({
            'song': song,
            'artist': artist,
            'entry_date': entry_date,
            'exit_date': exit_date,
            'total_days': total_days,
            'span_days': span_days,
            'peak_position': peak_position,
            'peak_date': peak_date,
            'time_to_peak': time_to_peak,
            'is_explicit': is_explicit,
            'album_type': album_type,
            'duration_ms': duration_ms,
            'total_tracks': total_tracks,
            'album_cover_url': album_cover_url,
            'popularity': popularity
        })
        
    return pd.DataFrame(song_metrics)

def classify_lifecycle_stages(df_cleaned, df_songs):
    """
    Joins daily dataset with song-level metadata to classify each row into a lifecycle stage:
    New Entry (<=7 days), Growth Phase, Peak Phase, Mature Phase, Decline Phase.
    """
    # Merge key fields
    df_merged = df_cleaned.merge(
        df_songs[['song', 'artist', 'entry_date', 'peak_date']],
        left_on=['song_normalized', 'artist_normalized'],
        right_on=['song', 'artist'],
        how='left',
        suffixes=('', '_song')
    )
    
    # Calculate age in days
    df_merged['age_days'] = (df_merged['date_parsed'] - df_merged['entry_date']).dt.days
    
    # Classify stage
    conditions = [
        df_merged['age_days'] <= 7,  # New Entry
        df_merged['position'] <= 10, # Peak Phase
        df_merged['date_parsed'] < df_merged['peak_date'], # Growth Phase
        (df_merged['date_parsed'] >= df_merged['peak_date']) & (df_merged['position'] <= 40), # Mature Phase
        (df_merged['date_parsed'] >= df_merged['peak_date']) & (df_merged['position'] > 40)   # Decline Phase
    ]
    
    choices = [
        'New Entry',
        'Peak Phase',
        'Growth Phase',
        'Mature Phase',
        'Decline Phase'
    ]
    
    df_merged['lifecycle_stage'] = np.select(conditions, choices, default='Mature Phase')
    
    # Drop redundant merged columns
    df_merged = df_merged.drop(columns=['song_song', 'artist_song'])
    
    return df_merged

def get_daily_churn_metrics(df_cleaned):
    """
    Computes daily entries, exits, churn rate, and Retention Stability Index (RSI).
    """
    unique_dates = np.sort(df_cleaned['date_parsed'].unique())
    daily_metrics = []
    
    # For day 0, churn is undefined
    daily_metrics.append({
        'date': unique_dates[0],
        'entries_count': 0,
        'exits_count': 0,
        'churn_rate': 0.0,
        'retention_rate': 1.0
    })
    
    for i in range(1, len(unique_dates)):
        prev_date = unique_dates[i-1]
        curr_date = unique_dates[i]
        
        prev_df = df_cleaned[df_cleaned['date_parsed'] == prev_date]
        curr_df = df_cleaned[df_cleaned['date_parsed'] == curr_date]
        
        prev_songs = set(prev_df['song_normalized'] + " - " + prev_df['artist_normalized'])
        curr_songs = set(curr_df['song_normalized'] + " - " + curr_df['artist_normalized'])
        
        new_entries = curr_songs - prev_songs
        exits = prev_songs - curr_songs
        retained = prev_songs.intersection(curr_songs)
        
        churn_rate = len(new_entries) / 50.0
        retention_rate = len(retained) / 50.0
        
        daily_metrics.append({
            'date': curr_date,
            'entries_count': len(new_entries),
            'exits_count': len(exits),
            'churn_rate': churn_rate,
            'retention_rate': retention_rate
        })
        
    return pd.DataFrame(daily_metrics)
