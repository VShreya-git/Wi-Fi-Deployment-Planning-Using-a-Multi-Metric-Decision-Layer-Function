"""Wi-Fi Network Health Index (NHI) and voice-call suitability check.

Reads the raw NetSim result files in data/ and calculates every metric from them.

NHI ranks the simulated networks against each other (0-10).
The decision uses fixed voice-call limits, so it does not depend on the
other networks in the dataset.
"""
import csv
import glob
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ================================================================
# 1. READ THE NETSIM RESULTS
# ================================================================
WIFI_LINK = '1'  # link between the wireless nodes and the access point


def read_netsim(path):
    """Return the average metrics for one NetSim results file."""
    with open(path, newline='', encoding='utf-8-sig') as f:
        rows = list(csv.reader(f))

    start = next(i for i, r in enumerate(rows) if r and r[0] == 'Application_Metrics')
    apps = [r for r in rows[start:] if len(r) > 10 and r[0].isdigit()]
    link = next(r for r in rows if r and r[0] == WIFI_LINK and r[1] == 'NA')

    def mean(col):
        return sum(float(r[col]) for r in apps) / len(apps)

    sent = sum(int(r[4]) for r in apps)
    received = sum(int(r[5]) for r in apps)
    return {
        'Nodes': len(apps),                       # one application per node
        'Throughput': mean(8),                    # Mbps per node
        'Delay': mean(9) / 1000,                  # microseconds to ms
        'Jitter': mean(10) / 1000,                # microseconds to ms
        'PacketLoss': 100 * (sent - received) / sent,
        # share of data frames sent over Wi-Fi that collided
        'CollisionRate': 100 * int(link[6]) / int(link[2]),
    }


def load_data(folder='data'):
    files = glob.glob(os.path.join(folder, '*.csv'))
    if not files:
        raise SystemExit(f'No NetSim files found in {folder}/')
    return sorted((read_netsim(p) for p in files), key=lambda d: d['Nodes'])


# ================================================================
# 2. VOICE-CALL LIMITS
# ================================================================
# Suitable:   up to 150 ms one-way delay, 30 ms jitter and 1% loss (common VoIP guideline)
# Acceptable: up to 400 ms one-way delay and 3% loss (ITU-T G.1010)
SUITABLE_DELAY_MS, SUITABLE_JITTER_MS, SUITABLE_LOSS = 150, 30, 1.0
ACCEPTABLE_DELAY_MS, ACCEPTABLE_LOSS = 400, 3.0

SUITABLE, ACCEPTABLE, UNSUITABLE = 'Suitable', 'Acceptable', 'Unsuitable'
COLORS = {SUITABLE: '#2ecc71', ACCEPTABLE: '#f1c40f', UNSUITABLE: '#e74c3c'}


def classify(row):
    """Classify one network using fixed voice-call limits."""
    if (row['Delay'] <= SUITABLE_DELAY_MS and row['Jitter'] <= SUITABLE_JITTER_MS
            and row['PacketLoss'] <= SUITABLE_LOSS):
        return SUITABLE
    if row['Delay'] <= ACCEPTABLE_DELAY_MS and row['PacketLoss'] <= ACCEPTABLE_LOSS:
        return ACCEPTABLE
    return UNSUITABLE


# ================================================================
# 3. NETWORK HEALTH INDEX
# ================================================================
def compute_weights(df):
    """Give a metric more weight as it gets worse, then normalise to 1."""
    w = pd.DataFrame({
        'w_T': 0.2 + 0.2 * (1 - df['Throughput'] / df['Throughput'].max()),
        'w_PL': 0.2 + 0.2 * df['PacketLoss'] / df['PacketLoss'].max(),
        'w_CR': 0.15 + 0.2 * df['CollisionRate'] / df['CollisionRate'].max(),
        'w_D': 0.15 + 0.15 * df['Delay'] / df['Delay'].max(),
        'w_J': 0.15 + 0.2 * df['Jitter'] / df['Jitter'].max(),
    })
    return w.div(w.sum(axis=1), axis=0)


def score(col, invert=False):
    """Min-max score from 0.05 (worst) to 1 (best)."""
    norm = (col - col.min()) / (col.max() - col.min() + 1e-6)
    if invert:
        norm = 1 - norm
    return norm.clip(0.05, 1)


def analyse(data):
    df = pd.DataFrame(data)
    df = pd.concat([df, compute_weights(df)], axis=1)
    df['score_T'] = score(df['Throughput'])
    df['score_D'] = score(df['Delay'], invert=True)
    df['score_PL'] = score(df['PacketLoss'], invert=True)
    df['score_CR'] = score(df['CollisionRate'], invert=True)
    df['score_J'] = score(df['Jitter'], invert=True)
    df['NHI'] = 10 * sum(df[f'score_{m}'] * df[f'w_{m}']
                         for m in ('T', 'PL', 'CR', 'D', 'J'))
    df['Decision'] = df.apply(classify, axis=1)
    return df


def first_unsuitable(df):
    """Smallest tested node count that is unsuitable, or None."""
    bad = df.loc[df['Decision'] == UNSUITABLE, 'Nodes']
    return None if bad.empty else int(bad.min())


# ================================================================
# 4. CHARTS
# ================================================================
def save(name):
    plt.tight_layout()
    plt.savefig(os.path.join('images', name), dpi=150)
    plt.close()


def make_charts(df):
    os.makedirs('images', exist_ok=True)
    nodes = df['Nodes'].astype(str)

    plt.figure(figsize=(9, 5))
    bars = plt.bar(nodes, df['NHI'], color=df['Decision'].map(COLORS), edgecolor='black')
    plt.bar_label(bars, fmt='%.2f', padding=3)
    for name, colour in COLORS.items():
        plt.bar(nodes, 0, color=colour, label=name)
    plt.title('Relative NHI, coloured by voice-call decision')
    plt.xlabel('Nodes')
    plt.ylabel('NHI (0-10)')
    plt.ylim(0, 11)
    plt.legend()
    save('nhi.png')

    plt.figure(figsize=(9, 5))
    plt.plot(df['Nodes'], df['PacketLoss'], 'o-', color='black', label='Packet loss')
    plt.axhspan(0, SUITABLE_LOSS, color=COLORS[SUITABLE], alpha=0.3, label='Suitable')
    plt.axhspan(SUITABLE_LOSS, ACCEPTABLE_LOSS, color=COLORS[ACCEPTABLE], alpha=0.3, label='Acceptable')
    plt.axhspan(ACCEPTABLE_LOSS, 17, color=COLORS[UNSUITABLE], alpha=0.15, label='Unsuitable')
    plt.title('Packet loss against voice-call limits')
    plt.xlabel('Nodes')
    plt.ylabel('Packet loss (%)')
    plt.ylim(0, 17)
    plt.xticks(df['Nodes'])
    plt.legend()
    save('packet_loss_limits.png')

    panels = [('Throughput', 'Throughput per node (Mbps)'), ('Delay', 'Delay (ms)'),
              ('PacketLoss', 'Packet loss (%)'), ('CollisionRate', 'Wi-Fi collision rate (%)'),
              ('Jitter', 'Jitter (ms)')]
    fig, axes = plt.subplots(3, 2, figsize=(11, 10))
    for ax, (col, title) in zip(axes.flat, panels):
        ax.plot(df['Nodes'], df[col], 'o-')
        ax.set_title(title)
        ax.set_xlabel('Nodes')
        ax.grid(alpha=0.4)
    axes.flat[-1].axis('off')
    save('metrics.png')

    parts = [('T', 'Throughput'), ('PL', 'Packet loss'), ('CR', 'Collision rate'),
             ('D', 'Delay'), ('J', 'Jitter')]
    plt.figure(figsize=(9, 5))
    bottom = np.zeros(len(df))
    for m, name in parts:
        part = (df[f'score_{m}'] * df[f'w_{m}'] * 10).to_numpy()
        plt.bar(nodes, part, bottom=bottom, label=name)
        bottom += part
    plt.title('What makes up the NHI')
    plt.xlabel('Nodes')
    plt.ylabel('NHI (0-10)')
    plt.legend()
    save('nhi_breakdown.png')

    plt.figure(figsize=(9, 5))
    for m, name in parts:
        plt.plot(df['Nodes'], df[f'w_{m}'], 'o-', label=name)
    plt.title('Metric weights as load increases')
    plt.xlabel('Nodes')
    plt.ylabel('Weight')
    plt.xticks(df['Nodes'])
    plt.grid(alpha=0.4)
    plt.legend()
    save('weights.png')


if __name__ == '__main__':
    result = analyse(load_data())
    print(result[['Nodes', 'Throughput', 'Delay', 'Jitter', 'PacketLoss',
                  'CollisionRate', 'NHI', 'Decision']].round(3).to_string(index=False))
    limit = first_unsuitable(result)
    print('\nNo tested network is unsuitable for voice calls.' if limit is None
          else f'\nFirst unsuitable for voice calls at: {limit} nodes')
    make_charts(result)
    print('Charts saved in images/')
