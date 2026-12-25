# Wi-Fi Deployment Planning Using a Multi-Metric Decision Layer

Developed as a team project for Wireless and Mobile Communications (BECE317L), a sixth-semester course in the B.Tech Electronics and Communication Engineering programme at VIT Chennai (January to May 2026).

## Overview

Wi-Fi planning often relies on a simple rule, such as a maximum number of users per access point (AP). This project asks how performance actually changes as more devices join one AP, and when the network stops being good enough for voice calls.

We simulated an IEEE 802.11 network in NetSim with 2 to 20 wireless nodes sending constant bit rate (CBR) traffic to a wired node through one AP. Each node sent 4,950 packets of 512 bytes, about 50 per second. We analysed the results in Python in two ways:

- **Network Health Index (NHI):** combines five metrics into one score from 0 to 10, to compare the simulated networks with each other.
- **Voice-call decision:** labels each network Suitable, Acceptable or Unsuitable using fixed delay, jitter and packet loss limits.

## Main result

| Nodes | Throughput per node (Mbps) | Delay (ms) | Jitter (ms) | Packet loss (%) | Wi-Fi collisions (%) | NHI | Voice calls |
|---:|---:|---:|---:|---:|---:|---:|---|
| 2 | 0.202 | 0.57 | 0.25 | 1.20 | 7.2 | 10.00 | 🟡 Acceptable |
| 4 | 0.199 | 0.89 | 0.51 | 2.99 | 17.5 | 8.68 | 🟡 Acceptable |
| 6 | 0.195 | 1.23 | 0.76 | 4.92 | 26.3 | 7.35 | 🔴 Unsuitable |
| 10 | 0.187 | 1.97 | 1.25 | 8.54 | 39.3 | 4.96 | 🔴 Unsuitable |
| 14 | 0.181 | 2.83 | 1.76 | 11.71 | 48.4 | 2.82 | 🔴 Unsuitable |
| 20 | 0.172 | 4.15 | 2.47 | 15.82 | 57.3 | 0.50 | 🔴 Unsuitable |

In this setup, packet loss is the limiting factor. Delay and jitter stay far below the voice limits at every size, but packet loss passes 3% between 4 and 6 nodes. At 20 nodes, more than half of the data frames sent over Wi-Fi collide. See [results.md](results.md) for the network diagrams and charts.

## Block diagram

```mermaid
flowchart LR
    A["NetSim simulation<br/>2, 4, 6, 10, 14, 20 nodes"] --> B["Raw results<br/>data/*.csv"]
    B --> C["Five metrics<br/>throughput, delay, jitter,<br/>packet loss, collision rate"]
    C --> D["Network Health Index<br/>relative score, 0-10"]
    C --> E["Voice-call decision<br/>Suitable / Acceptable / Unsuitable"]
    D --> F["Charts and results table"]
    E --> F
```

## Background

IEEE 802.11 networks use a MAC-layer protocol called CSMA/CA (Carrier Sense Multiple Access with Collision Avoidance) to arbitrate shared-medium access. Since wireless nodes cannot detect collisions while transmitting (unlike wired Ethernet's CSMA/CD), 802.11 relies on collision avoidance rather than detection:

* Before transmitting, a node senses the channel and waits if it's busy: If the channel is free, the node waits a random backoff interval before transmitting, reducing the chance two nodes transmit simultaneously.
* If a collision does occur, the sender doesn't receive an ACK, assumes a collision happened, and doubles its contention window (binary exponential backoff) before retrying

This mechanism, formally analyzed in Bianchi's Distributed Coordination Function (DCF) model (Bianchi, 2000), is efficient at low node density but degrades non-linearly as more nodes contend for the same AP. As node count rises:

* The probability of simultaneous transmission attempts increases → collision rate rises
* Nodes spend more time backing off and retrying → delay and jitter rise
* Failed/retried packets consume airtime without delivering data → effective throughput falls
* Retry limits are eventually exceeded → packets are dropped, raising packet loss

These five effects are coupled — they don't degrade independently — which is precisely why a single metric (e.g., just throughput) gives an incomplete picture of network health, and motivates a composite index approach.

## Method

### Metrics

All metrics are calculated by `wifi_nhi.py` from the raw NetSim files in `data/`.

- **Throughput, delay and jitter:** average across all nodes
- **Packet loss:** share of generated packets that never reached the wired node
- **Wi-Fi collision rate:** share of data frames sent over the Wi-Fi link that collided, including retransmissions

### 1. Network Health Index

1. **Score each metric** from 0.05 (worst) to 1 (best) using min-max scaling. For delay, jitter, packet loss and collision rate, lower is better, so the score is inverted.
2. **Weight each metric.** A metric's weight grows as it gets worse. For packet loss: `w_PL = 0.2 + 0.2 × (PacketLoss / PacketLoss_max)`. All weights are then scaled to add up to 1.
3. **Combine:** `NHI = 10 × Σ(weight × score)`

Because the scaling uses the best and worst networks in the dataset, the NHI is a **relative** score. It ranks these networks but does not say whether one is good in absolute terms.

### 2. Voice-call decision

| Label | One-way delay | Jitter | Packet loss | Basis |
|---|---|---|---|---|
| 🟢 Suitable | up to 150 ms | up to 30 ms | up to 1% | Common VoIP guideline |
| 🟡 Acceptable | up to 400 ms | not limited | up to 3% | ITU-T G.1010 |
| 🔴 Unsuitable | above 400 ms | not limited | above 3% | Fails the Acceptable limits |

These limits are fixed, so a network's label does not depend on the other networks in the dataset.

## Running it

```bash
pip install pandas numpy matplotlib
python wifi_nhi.py
```

This reads the files in `data/`, prints the results and saves the charts in `images/`.

## Limitations

- Only six network sizes were simulated, with one AP and one traffic type.
- The traffic was CBR, not real voice calls.
- Each network size has one simulation run, so there are no error bars.
- The delay is only for this small simulated network. Real calls also include codec, buffering and internet delay.
- Packet loss depends on how many times a node retries after a collision. The NetSim retry limit was not varied, and real Wi-Fi devices may retry more often and lose fewer packets.
- The base weights in the NHI were chosen by us and have not been validated against user experience.

## Revision note

Revised in December 2026. The first version (July 2026) set its decision thresholds from percentiles of the dataset. This version uses fixed voice-call limits, calculates every metric directly from the raw NetSim files, measures collisions on the Wi-Fi link only, and uses jitter in place of backoff failure rate.

## Team and Contributions

| Member | Main focus |
|---|---|
| **Janaki R** | Python code: NHI calculation, classification and charts |
| **V Shreya** | Dataset collection from the NetSim simulations |
| **G R Shivaranjani** | Documentation |

## Tools

NetSim, Python 3, pandas, NumPy, Matplotlib

## References

- G. Bianchi, "Performance analysis of the IEEE 802.11 distributed coordination function," IEEE Journal on Selected Areas in Communications, 2000.
- ITU-T Recommendation G.1010, "End-user multimedia QoS categories," 2001.
- ITU-T Recommendation G.114, "One-way transmission time," 2003.
