
# Test Log – News Headline Categorizer

## Project Testing

| Test ID | Test Case | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| TC01 | Upload valid CSV file | CSV should upload successfully | As expected | Pass |
| TC02 | Upload empty CSV | Error message should appear | As expected | Pass |
| TC03 | Upload CSV with missing columns | Missing columns should be identified | As expected | Pass |
| TC04 | Upload CSV with duplicate headlines | Duplicate headlines should be removed | As expected | Pass |
| TC05 | Upload CSV with empty headlines | Empty headlines should be excluded | As expected | Pass |
| TC06 | Generate Daily Brief | Neutral brief should be generated | As expected | Pass |
| TC07 | Verify source headline IDs | Every displayed sentence should have valid IDs | As expected | Pass |
| TC08 | Check 200-word limit | Brief should not exceed 200 words | As expected | Pass |
| TC09 | Categorize news headlines | Headlines should receive allowed categories | As expected | Pass |
| TC10 | Filter news by category | Only selected category should appear | As expected | Pass |
| TC11 | Detect clickbait headlines | Clickbait status and reason should appear | As expected | Pass |
| TC12 | Test API rate limit handling | User-friendly error should appear | As expected | Pass |

## Prompt Improvement

- Initial prompt was tested.
- JSON validation error was identified in Daily Brief generation.
- Prompt and response handling were updated.
- Daily Brief was tested again successfully.

## Responsible AI Checks

- Only uploaded dataset information is used.
- Source headline IDs are validated.
- Unsupported sentences are excluded.
- Daily Brief is limited to 200 words.
- AI-generated classifications are reviewed.
- API keys are stored in environment variables.
