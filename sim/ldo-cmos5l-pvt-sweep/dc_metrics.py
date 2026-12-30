"""Reader for ngspice `wrdata` output files."""


def read_wrdata(path, ncols):
    """Return the file's lines as lists of floats, or [] if it does not exist.

    Lines with fewer than `ncols` fields are skipped.  ngspice's `wrdata`
    writes a (scale, value) pair per requested vector, so the values are in
    the odd columns."""
    rows = []
    try:
        with open(path) as f:
            for line in f:
                parts = line.split()
                if len(parts) < ncols:
                    continue
                rows.append([float(x) for x in parts])
    except FileNotFoundError:
        return []
    return rows
