# Results

## Simulated networks in NetSim

### 2 nodes

![NetSim network with 2 nodes](images/topology_02.png)

### 10 nodes

![NetSim network with 10 nodes](images/topology_10.png)

### 14 nodes

![NetSim network with 14 nodes](images/topology_14.png)

### 20 nodes

![NetSim network with 20 nodes](images/topology_20.png)

## Analysis

### Packet loss against voice-call limits

![Packet loss against voice-call limits](images/packet_loss_limits.png)

Packet loss passes the 3% limit between 4 and 6 nodes.

### Network Health Index

![Network Health Index](images/nhi.png)

The NHI compares these six networks with each other. The colours show the separate voice-call decision.

### Performance metrics

![Performance metrics](images/metrics.png)

Every metric gets worse as nodes are added.

### What makes up the NHI

![What makes up the NHI](images/nhi_breakdown.png)

All five metrics lose score as the network becomes busier.

### Metric weights

![Metric weights](images/weights.png)

Packet loss has the largest weight at every network size.
