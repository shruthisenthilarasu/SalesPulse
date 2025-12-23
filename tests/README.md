# SalesPulse Test Suite

Comprehensive unit tests for the SalesPulse analytics pipeline, focusing on correctness, edge cases, and data consistency.

## Test Structure

### Core Module Tests

- **`test_models.py`**: Tests for data models (Order, Customer, Product, Channel)
  - Validation rules
  - Type checking
  - Business rule enforcement

- **`test_ingestion.py`**: Tests for data ingestion
  - CSV reading and parsing
  - Source type handling
  - Error handling and statistics
  - Column name variations

- **`test_ingestion_edge_cases.py`**: Edge case tests for ingestion
  - Very large numbers
  - Negative values (rejection)
  - Special characters
  - Unicode handling
  - Date format variations
  - Statistics accuracy

- **`test_transform.py`**: Tests for data transformations
  - Timestamp normalization
  - Currency normalization
  - Product/channel name normalization
  - Deduplication strategies
  - Pipeline execution

- **`test_transform_edge_cases.py`**: Edge case tests for transformations
  - Extreme values
  - Empty inputs
  - Data consistency
  - Idempotency
  - Field preservation

- **`test_storage.py`**: Tests for storage backend
  - Database initialization
  - Data insertion
  - Query execution
  - Metrics computation

- **`test_metrics.py`**: Tests for metric definitions and calculations
  - Metric creation and validation
  - SQL generation
  - Calculation correctness
  - Time grain handling
  - Dimension filtering
  - Edge cases (empty data, large numbers)

- **`test_analytics_aggregations.py`**: Tests for time-based aggregations
  - Daily/weekly/monthly aggregation
  - Period-over-period comparisons
  - Empty data handling
  - Date boundary cases
  - Dimension-based aggregation

## Running Tests

### Run All Tests

```bash
pytest tests/
```

### Run Specific Test Files

```bash
pytest tests/test_metrics.py
pytest tests/test_ingestion.py
pytest tests/test_transform.py
```

### Run Specific Tests

```bash
pytest tests/test_metrics.py::test_metric_calculation_correctness
pytest tests/test_ingestion.py::test_malformed_data_handling
```

### Run with Coverage

```bash
pytest tests/ --cov=salespulse --cov-report=html
```

### Run with Verbose Output

```bash
pytest tests/ -v
```

## Test Coverage

The test suite focuses on:

### Correctness
- **Mathematical accuracy**: Revenue calculations, averages, counts
- **SQL generation**: Valid SQL queries with correct syntax
- **Data integrity**: Values preserved through transformations

### Edge Cases
- **Empty datasets**: Graceful handling of no data
- **Extreme values**: Very large/very small numbers
- **Invalid inputs**: Rejection of invalid data
- **Boundary conditions**: Date boundaries, zero values
- **Missing data**: Handling of null/missing fields

### Data Consistency
- **Pipeline consistency**: Data integrity through transformations
- **Round-trip consistency**: Values preserved correctly
- **Validation enforcement**: Business rules enforced

## Key Test Patterns

### Database Setup
Tests use in-memory databases for isolation:

```python
def create_test_database():
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    # Add test data
    return db
```

### Data Validation
Tests verify that invalid data is rejected:

```python
def test_negative_revenue_rejected():
    # Should raise ValueError or be filtered out
    with pytest.raises(ValueError):
        Order(..., revenue=-100.0)
```

### Calculation Correctness
Tests verify mathematical accuracy:

```python
def test_metric_calculation_correctness():
    # Insert known data
    # Calculate metric
    # Verify result matches expected value
    assert total_revenue == pytest.approx(300.0, rel=0.01)
```

## Test Data

Test data is created programmatically in tests. Some tests use temporary CSV files that are cleaned up after execution.

## Continuous Integration

Tests are designed to:
- Run quickly (< 5 seconds total)
- Be deterministic (no random data)
- Be isolated (no external dependencies)
- Clean up after themselves (temporary files, in-memory DBs)

## Adding New Tests

When adding new functionality:

1. **Add correctness tests**: Verify basic functionality works
2. **Add edge case tests**: Test boundary conditions and error cases
3. **Add consistency tests**: Verify data integrity is maintained
4. **Use descriptive names**: Test names should clearly describe what they test
5. **Isolate tests**: Each test should be independent
6. **Clean up**: Remove temporary files and close connections

## Test Philosophy

We prioritize:
- **Correctness over coverage**: Better to test critical paths thoroughly
- **Edge cases**: Unusual inputs that could break the system
- **Data consistency**: Ensuring data integrity throughout the pipeline
- **Clarity**: Tests serve as documentation

We avoid:
- Testing implementation details
- Over-testing simple getters/setters
- Tests that are hard to understand
- Flaky or non-deterministic tests

