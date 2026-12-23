# Savanna Fresh Cold-Chain Monitoring

## Real-Time IoT Pipeline with Live Dashboard and SMS Alert

**Advanced Business Intelligence (BIT 2401) - Assignment 2 (Week 9 Lab 3, Option B)**

Jomo Kenyatta University of Agriculture and Technology (JKUAT)

| Item | Details |
|---|---|
| Student name | [Student Name] |
| Registration number | [Registration Number] |
| Group number | [Group Number] |
| Department | [Department] |
| Lecturer | [Lecturer] |
| Submission date | [Submission Date] |

**Declaration**

I/We declare that this report is my/our own work, that the implementation described was built and tested as documented, and that all sources and tools used are acknowledged according to JKUAT academic integrity rules.

Signature: ______________________    Date: ______________________

\pagebreak

{{TOC}}

{{LOF}}

{{LOT}}

## Abbreviations and Terminology

| Term | Meaning |
|---|---|
| ABI | Advanced Business Intelligence |
| API | Application Programming Interface |
| AT | Africa's Talking (SMS gateway) |
| BI | Business Intelligence |
| CDC | Change Data Capture |
| DB | Database |
| E2E | End-to-end |
| EAT | East Africa Time (UTC+3) |
| IoT | Internet of Things |
| ISR | In-Sync Replicas (Kafka) |
| JDK | Java Development Kit |
| JSON | JavaScript Object Notation |
| KRaft | Kafka Raft metadata mode (Kafka without ZooKeeper) |
| LEO | Log End Offset (Kafka) |
| p50 / p95 | 50th / 95th percentile |
| SMS | Short Message Service |
| SQLite | Embedded relational database |
| UI / UX | User Interface / User Experience |
| UTC | Coordinated Universal Time |
| WAL | Write-Ahead Logging (SQLite) |
| Watermark | Event-time progress estimate used to close windows |

# Chapter 1: Introduction

## 1.1 Project background

Savanna Fresh Foods is a Kenyan agri-retail chain with refrigerated storage rooms across its branches. Perishable produce, dairy and seafood must stay within a narrow temperature band; a cold room that drifts above 8 °C for even a few minutes can spoil stock worth hundreds of thousands of shillings. In the Week 8 case study, a cold-room outage was discovered weeks after the spoilage had already happened - the classic failure of batch-only reporting.

This project implements the Week 9 Lab 3 brief: a real-time IoT pipeline that ingests temperature readings, processes them with event-time semantics, detects sustained breaches, alerts an operator by SMS, and serves a live dashboard. It is a complete, locally executable system using a real Apache Kafka broker on Windows without Docker.

## 1.2 Problem statement

Cold-chain operators face four problems that a static report cannot solve:

1. **Latency** - by the time a monthly report shows an outage, the stock is lost.
2. **Noisy data** - field sensors deliver late, duplicated, out-of-order and malformed readings over unreliable networks; naive processing either crashes or double counts.
3. **False alarms versus real breaches** - a single hot reading is usually a door opening or sensor noise; a five-minute sustained breach is an emergency. The system must distinguish them.
4. **Trust** - an operator must be able to see *when* the displayed data was last updated, or they will not act on it.

## 1.3 Project justification

The system demonstrates the core BI transition from *descriptive batch reporting* to *operational, event-driven decisioning*. Every architectural choice is tied to a business decision the pipeline supports (spot a breach, notify the right person, prove what happened afterwards). The technologies are free and open source, run on an ordinary Windows laptop, and reflect the tools used in the course notes (Kafka, SQLite, Streamlit, Africa's Talking).

## 1.4 Main objective

To design, implement, test and document a real-time cold-chain monitoring pipeline that ingests IoT temperature events, processes them with event-time windowing and watermark-based late-data handling, detects sustained temperature breaches, sends SMS alerts, and presents a live BI dashboard - all running locally on Windows without Docker.

## 1.5 Specific objectives

1. Simulate a realistic multi-room sensor fleet including deliberately damaged data.
2. Operate a genuine Kafka-compatible broker with topics, partitions, consumer groups and offsets.
3. Implement five-minute tumbling windows with a documented watermark and allowed-lateness policy.
4. Suppress duplicates and reject invalid events without losing valid data.
5. Detect a temperature above 8 °C sustained for five minutes and notify exactly once per incident.
6. Persist events, aggregates, incidents, notifications and latency samples in SQLite.
7. Serve a nine-page professional BI dashboard with a mandatory "data as of" indicator.
8. Measure end-to-end latency and demonstrate broker-backed consumer offset recovery.
9. Integrate the Africa's Talking sandbox SMS API with honest delivery semantics.
10. Deliver complete documentation, evidence and a portable project that runs after being copied to another machine.

## 1.6 Scope

**In scope:** simulated sensors, one Kafka broker, one stream processor, SQLite storage, the Streamlit dashboard, sandbox SMS, latency measurement, recovery testing, documentation and packaging.

**Out of scope:** physical sensor hardware, cloud infrastructure, multi-node Kafka clusters, production SMS delivery, authentication of dashboard users, and mobile clients.

## 1.7 Expected outcomes

A working system that another student can install from a copied folder, a dashboard that visibly updates within seconds of new data, a confirmed five-minute breach alert, measured p50/p95 latency, a documented consumer-recovery demonstration, and a full academic report with genuine evidence.

# Chapter 2: Requirements Analysis

## 2.1 Functional requirements

| ID | Requirement |
|---|---|
| F1 | Ingest continuous JSON temperature events from multiple simulated sensors |
| F2 | Publish events to a Kafka-compatible broker keyed by sensor |
| F3 | Compute five-minute tumbling-window aggregates (average, minimum, maximum, count) per sensor |
| F4 | Handle late and out-of-order events with a documented watermark policy |
| F5 | Record events that arrive after their window closed |
| F6 | Drop duplicate events and reject invalid events with reasons |
| F7 | Detect a temperature above 8 °C sustained for five minutes |
| F8 | Send exactly one SMS per confirmed incident through Africa's Talking (sandbox) |
| F9 | Resolve incidents when temperature recovers |
| F10 | Display a live dashboard with overview, rooms, sensors, history, events, alerts, notifications, health and settings |
| F11 | Show a visible "data as of" timestamp and freshness indicator |
| F12 | Measure end-to-end latency and expose p50/p95 |
| F13 | Survive consumer failure and resume from committed offsets |
| F14 | Provide start/stop/setup/test scripts and documentation |

Table: Functional requirements

## 2.2 Non-functional requirements

| ID | Requirement |
|---|---|
| N1 | Run on Windows 10/11 without Docker or WSL |
| N2 | No paid services; sandbox SMS only |
| N3 | Secrets never stored in source code or shown in output |
| N4 | Portable: works after the project folder is copied elsewhere |
| N5 | Processing must be deterministic enough to unit test |
| N6 | Dashboard usable on a laptop screen and responsive at narrow widths |
| N7 | At-least-once delivery with idempotent storage (no double counting) |
| N8 | No silent failures: errors are recorded and visible |

Table: Non-functional requirements

## 2.3 Hardware and software requirements

| Item | Requirement |
|---|---|
| OS | Windows 10/11 (64-bit) |
| CPU / RAM | 2+ cores, 8 GB (tested on 4 vCPU / 16 GB) |
| Disk | ~1 GB for Kafka distribution, Python packages and data |
| Python | 3.10+; 3.12 verified baseline, 3.13 tested |
| Java | JDK 17+ (Kafka broker) |
| Broker | Apache Kafka 4.4.0 (KRaft), bundled under vendor/ |
| Browser | Any modern browser for the dashboard |

## 2.4 User requirements

- A cold-chain supervisor needs to see the current state of every room at a glance and know how fresh it is.
- An operations manager needs to be alerted by SMS when a room has genuinely been too warm for too long.
- A data/BI analyst needs event history, aggregates, late/duplicate/invalid statistics and pipeline health.
- A developer/administrator needs to start, stop, test and relocate the system with simple commands.

## 2.5 Business rules

| ID | Rule |
|---|---|
| BR1 | The safe upper limit for chilled rooms is 8 °C (strictly above is a breach) |
| BR2 | A breach alerts only after being sustained for five minutes of event time |
| BR3 | Recovery requires temperature at or below 7.5 °C (0.5 °C hysteresis) |
| BR4 | One notification per incident; retries are separate attempts, never a second alert |
| BR5 | Aggregates already published are never silently restated; excluded late events are counted |
| BR6 | Sandbox SMS is a simulation and is never reported as handset delivery |

## 2.6 Temperature threshold and alert requirements

The alert rule is: **alert when a storage room's temperature stays above 8 °C for at least 300 seconds of event time**. The rule is evaluated on event timestamps (not wall clock), one incident is tracked per room, and the notification is sent exactly once at confirmation. A short excursion (under five minutes) is recorded as an incident but never alerts - this prevents door-open spikes from paging operators at night.
