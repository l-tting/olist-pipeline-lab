# Lesson 2: Incremental Loads

**Course:** Olist Data Engineering & Data Mining Project  
**Status:** In progress

## 1. Learning Objectives

By the end of this lesson, you should be able to:

- Distinguish full loads from incremental loads.
- Explain how a pipeline identifies new or changed records.
- Explain watermarks and why they must advance safely.
- Understand why a source modification timestamp is more useful than an order purchase timestamp for change tracking.
- Use lookback windows to reduce the risk of missing late-arriving records.
- Use upserts to insert new records and update existing records.
- Record pipeline executions in a run log.
- Test incremental loading against a static dataset by simulating time.

## 2. Full Load vs Incremental Load

### 2.1 Full Load

A full load copies every row from the source table into its destination every time the pipeline runs.

Imagine photocopying the entire filing cabinet every day, even when only one document has changed.

Our current `stage.py` uses a full-load approach. It reads complete source tables and replaces their destination contents.

### 2.2 Incremental Load

An incremental load identifies and copies only records that are new or have changed since the previous successful run.

For example, suppose an orders table contains 1,000,000 records, but only 800 orders have been created or updated since the last run.

An incremental loader aims to process those 800 relevant records rather than reloading all 1,000,000.

| Full Load | Incremental Load |
|---|---|
| Reads all source rows | Reads rows identified as new or changed |
| Often replaces destination contents | Inserts new rows and updates existing rows |
| Simple to implement | Requires change tracking and recovery logic |
| Can become expensive at scale | Can reduce repeated processing |
| Usually does not preserve previous versions | Can be extended to preserve history |

## 3. Why Order Purchase Time Is Not Enough

An Olist order has a purchase timestamp, but its status can change after purchase.

For example:

```text
Order purchased
      |
      v
Approved
      |
      v
Handed to carrier
      |
      v
Delivered
```

The purchase timestamp describes when the customer placed the order.

It does not change when the order is later approved, shipped or delivered.

If an incremental loader uses only `order_purchase_timestamp` to identify changes, it may miss updates to old orders.

For example:

- An order was purchased on December 1.
- It was delivered on December 8.
- The purchase timestamp remains December 1.
- A loader checking only purchase timestamps may not recognize the later delivery update.

We therefore need a timestamp representing when the source record was last modified.

## 4. `updated_at` and the Olist Simulation

A common source-system design includes an `updated_at` column that changes whenever a record is created or modified.

For example:

| order_id | order_status | updated_at |
|---|---|---|
| A001 | approved | 2026-12-01 10:00 |
| A002 | shipped | 2026-12-05 14:30 |
| A003 | delivered | 2026-12-08 09:15 |

The `updated_at` column allows the loader to identify recently modified records.

### The Olist limitation

The Olist public dataset is static historical data. It does not provide a genuine continuously updated source table or a reliable source modification timestamp for every order.

For this lesson, we simulate that source-system behaviour by adding an `updated_at` value to `source_db`.

The planned approach is to derive a simulated timestamp from the available order lifecycle timestamps:

- `order_purchase_timestamp`
- `order_approved_at`
- `order_delivered_carrier_date`
- `order_delivered_customer_date`

The latest available lifecycle timestamp will represent the simulated last-update time.

This is an educational approximation. It is not a genuine audit timestamp supplied by Olist, and it cannot reconstruct every historical change that may have happened between events.

**Implementation note:** The actual SQL should be documented after inspecting the real column types and implementing the source modification.

## 5. Watermarks

A watermark is a saved position indicating how far a pipeline has processed.

Imagine reading a book and placing a bookmark on the last page you completed.

The next time you continue, you start from that position instead of reading the entire book again.

For this project, the watermark represents the latest source `updated_at` value successfully processed.

### 5.1 Why Do We Need a Watermark?

Without a watermark, the loader would not know where the previous run stopped.

It would have to either:

- Read everything again.
- Guess which records are new.
- Depend on some other form of change tracking.

A watermark gives the pipeline a reliable starting point for its next extraction.

### 5.2 Where Do We Store It?

We store the watermark in the run log table.

The run log records the previous and new watermark values alongside the details of each execution.

A failed run must not incorrectly advance the saved watermark beyond data that was never successfully loaded.

## 6. Lookback Windows

A lookback window deliberately re-reads a period before the previous watermark.

For this lesson, we use a three-day lookback.

Suppose the saved watermark is:

```text
2026-12-10 08:00:00
```

A three-day lookback means the next extraction begins around:

```text
2026-12-07 08:00:00
```

The loader re-reads records from that overlap period as well as newer records.

### Why Do We Need a Lookback?

Data can arrive late.

A source record may be inserted or updated after the time when the pipeline would normally have passed its timestamp.

The lookback gives the pipeline another opportunity to capture such records.

### Limitation

A lookback does not guarantee that no changes will ever be missed.

A change arriving later than the lookback period can still require a backfill or reconciliation process.

## 7. Upserts

An upsert combines two operations:

- **Insert:** Add a record if its key does not exist in the destination.
- **Update:** Modify the existing record if its key already exists.

For our orders table, the matching key is `order_id`.

Example:

| Source record | Does destination already have `order_id`? | Action |
|---|---|---|
| New order A | No | Insert |
| Updated order B | Yes | Update |
| Re-read order C | Yes | Update existing row |

The important property is that re-reading an order should not create a second row with the same `order_id`.

### 7.1 PostgreSQL Upsert

PostgreSQL supports upserts through:

`INSERT ... ON CONFLICT ... DO UPDATE`

Conceptual example:

```sql
INSERT INTO staging.orders (
    order_id,
    order_status,
    updated_at
)
VALUES (
    :order_id,
    :order_status,
    :updated_at
)
ON CONFLICT (order_id)
DO UPDATE SET
    order_status = EXCLUDED.order_status,
    updated_at = EXCLUDED.updated_at;
```

Here:

- `order_id` identifies the order.
- `ON CONFLICT` handles an existing order.
- `EXCLUDED` refers to the incoming row.
- `DO UPDATE` changes the existing destination record.

The destination must have a suitable unique constraint or primary key on `order_id` for this conflict-handling approach.

This is a conceptual example. The actual SQL should match the implementation in `incremental_orders.py`.

## 8. Run Log

A run log is the pipeline's execution diary.

It records what happened during each execution.

It should help us answer:

- When did the run start?
- When did it finish?
- Did it succeed or fail?
- How many records were processed?
- What watermark did it start from?
- What watermark did it finish at?
- If it failed, what error occurred?

A conceptual run-log structure:

| Field | Purpose |
|---|---|
| `run_id` | Identifies one execution |
| `started_at` | When the run began |
| `finished_at` | When the run ended |
| `status` | Success or failure |
| `rows_processed` | Number of source rows handled |
| `watermark_before` | Saved position before the run |
| `watermark_after` | New position after the run |
| `error_message` | Failure details, if any |

The actual table definition should be documented after it has been implemented and inspected.

## 9. Simulating Time with a Static Dataset

Olist is a fixed historical dataset. We cannot wait for new real orders to arrive.

Instead, the loader accepts a pretend current date, sometimes called an **as-of date**.

This allows us to simulate multiple runs.

For example:

1. Run the loader as if today were an earlier date.
2. Record the watermark and loaded records.
3. Run it again with a later pretend date.
4. Check that only eligible new or changed records are processed, including the lookback period.
5. Run it again to verify that re-reading records does not create duplicates.

The simulation date must be applied consistently to the extraction logic.

The exact behaviour should be confirmed from the implementation and tests.

## 10. Planned Implementation Sequence

The implementation is being developed in:

`incremental_orders.py`

| Step | Work | Status |
|---|---|---|
| 1 | Inspect `source_db.orders` and timestamp column types | Pending verification |
| 2 | Add simulated `updated_at` to source orders | Planned |
| 3 | Create or inspect the destination orders table and unique key | Planned |
| 4 | Create the run log structure | Planned |
| 5 | Read the previous successful watermark | Planned |
| 6 | Apply the three-day lookback and simulated as-of date | Planned |
| 7 | Upsert records using `order_id` | Planned |
| 8 | Advance the watermark only after successful processing | Planned |
| 9 | Test first run, later run, repeated run and failure behaviour | Planned |

Update this table as each step is implemented and verified.

Do not mark a step complete merely because code has been written.

## 11. Test Scenarios

The incremental loader should eventually be tested against these cases:

### Test 1: Initial Load

With no previous watermark, the loader processes the intended initial set of orders.

### Test 2: Later Run

A later simulated date processes records eligible since the previous run.

### Test 3: Existing Order Update

A changed order updates the existing destination row.

### Test 4: New Order

A new source order is inserted into the destination.

### Test 5: Lookback Overlap

Records inside the previous three-day window are re-read safely.

### Test 6: Repeated Run

Running the loader again does not create duplicate `order_id` values.

### Test 7: Failure

A failed run does not advance the successful watermark incorrectly.

### Test 8: No New Data

A run with no eligible changes completes safely.

Record actual results after running the tests.

## 12. Exercises

1. Why can `order_purchase_timestamp` miss a later order-status change?
2. What does a watermark remember?
3. Why do we re-read three days before the watermark?
4. How does an upsert prevent duplicate orders?
5. Why should a failed run not advance the successful watermark?
6. What can a three-day lookback still fail to capture?
7. Why are we simulating `updated_at` instead of claiming Olist supplied it?

## 13. Key Takeaways

- A full load repeatedly copies the complete source table.
- An incremental load targets new and changed records.
- Change detection needs a suitable source modification timestamp or another reliable change-tracking mechanism.
- A watermark records pipeline progress.
- A lookback window helps capture late-arriving data.
- An upsert makes reprocessing safe when records are matched by a stable key.
- A run log supports monitoring, debugging and recovery.
- Because Olist is static, this project simulates time and source updates for learning.