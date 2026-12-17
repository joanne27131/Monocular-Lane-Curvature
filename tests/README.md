# Calibration tests

Run deterministic synthetic tests from the repository root in an environment
with OpenCV and NumPy.

```powershell
python -B -m unittest discover -s tests -v
```

The fixtures are independent of the private calibration and JPEG files.
