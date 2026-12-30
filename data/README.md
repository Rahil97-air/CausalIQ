# Experiment data

Kevin Hillstrom's [MineThatData email experiment](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html) records two weeks of outcomes for 64,000 customers. The repository excludes the customer-level file. Review the original source terms for your intended use.

From the repository root run `python prepare_data.py`. This downloads the [scikit-uplift mirror](https://github.com/maks-sh/scikit-uplift-data/releases/download/hillstrom-v1/hillstorm_no_indices.csv.gz) and verifies the compressed bytes before writing `data/hillstrom.csv.gz`. The Windows launcher performs this step automatically. Subsequent launches verify the existing copy without fetching it.

If you already have CausalIQ V3, copy its compressed file into this folder or run the following command with the correct source path.

```powershell
py -3.11 prepare_data.py "C:\Downloads\CausalIQ-v3\CausalIQ-v3\data\hillstrom.csv.gz"
```

Expected SHA-256 is `bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f`. Keep the file compressed. A mismatch stops setup without replacing the existing copy.
