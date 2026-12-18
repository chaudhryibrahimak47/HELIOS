"""Stream SWAN-SF without extracting member paths onto Windows."""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
import gzip
import hashlib
import io
import json
import os
import re
import tarfile

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as csv
import pyarrow.parquet as pq

from .common import DATA, RESULTS, atomic, config, save_json, save_table
from .features import DISPLAY_PARAMETERS, FEATURES, PARAMETERS, STATES, window_features

SETTINGS = config("dataset")
CADENCE = pd.Timedelta(minutes=SETTINGS["cadence_minutes"])
OBSERVATION = pd.Timedelta(hours=SETTINGS["observation_hours"])
HORIZON = pd.Timedelta(hours=SETTINGS["prediction_hours"])
SLOTS = OBSERVATION // CADENCE
CATALOG = "integrated_flare_data/goes_flares_integrated.csv"
MD5 = {
    "partition1_instances": "b54602205c0a0d997501043ad8364e4f",
    "partition2_instances": "6122eaa088c2ae75551c6f12efa3d081",
    "partition3_instances": "4b291532dc5d17b327807957c314f03f",
    "partition4_instances": "f0cee52b3e5346eaaa5a2fc6bc05bd64",
    "partition5_instances": "425e58374798e4c34cc99375c0d2bc27",
    "SWAN": "379da8ba2920a82c81d1c4d3293fc709",
    "addenda": "82c4ab7d6593cb34dfb4d9c216767eae",
}
MAGNETIC_COLUMNS = (
    "TOTUSJH TOTBSQ TOTPOT TOTUSJZ ABSNJZH SAVNCPP USFLUX TOTFZ MEANPOT EPSZ MEANSHR "
    "SHRGT45 MEANGAM MEANGBT MEANGBZ MEANGBH MEANJZH TOTFY MEANJZD MEANALP TOTFX EPSY EPSX R_VALUE"
).split()
GEO_COLUMNS = "CRVAL1 CRLN_OBS CRLT_OBS CRVAL2 HC_ANGLE SPEI LAT_MIN LON_MIN LAT_MAX LON_MAX".split()
HISTORY_COLUMNS = [
    f"{cls}FLARE{label}{loc}"
    for loc in ("", "_LOC") for cls in "BCMX" for label in ("", "_LABEL")
]
COLUMNS = ["Timestamp", *MAGNETIC_COLUMNS, *GEO_COLUMNS, "QUALITY",
           *HISTORY_COLUMNS, "XR_MAX", "XR_QUAL", "IS_TMFI"]
STRING_COLUMNS = {"SPEI", "IS_TMFI", *(n for n in HISTORY_COLUMNS if "_LABEL" in n)}
SCHEMA = {name: pa.string() if name in STRING_COLUMNS else pa.float64() for name in COLUMNS}
SCHEMA["Timestamp"] = pa.timestamp("s")
NULLS = ["", "None", "NaN", "nan", "null", "NULL", "NA", "N/A"]
MEMBER = re.compile(
    r"partition(?P<partition>[1-5])/(?P<folder>FL|NF)/"
    r"(?P<label>FQ|(?P<magnitude>[ABCMX]\d+(?:\.\d+)?)@(?P<event>\d+):(?P<verification>\w+))"
    r"_ar(?P<harp>\d+)_s(?P<start>[^_]+)_e(?P<last>[^_]+)\.csv"
)


class HashReader:
    def __init__(self, stream):
        self.stream = stream
        self.md5 = hashlib.md5(usedforsecurity=False)
        self.sha256 = hashlib.sha256()

    def read(self, size=-1):
        block = self.stream.read(size)
        self.md5.update(block)
        self.sha256.update(block)
        return block


def find_archive(stem):
    candidates = [p for p in (DATA / "raw").iterdir()
                  if p.name.lower() in {stem.lower() + s for s in (".tar.gz", ".tgz", ".tar", "")}]
    if len(candidates) != 1:
        raise FileNotFoundError(f"Expected one local archive for {stem}, found {len(candidates)}")
    return candidates[0]


@contextmanager
def archive_stream(path):
    with path.open("rb", buffering=4 * 1024 * 1024) as stream:
        reader = HashReader(stream)
        with gzip.GzipFile(fileobj=reader) as decompressed:
            with tarfile.open(fileobj=decompressed, mode="r|", bufsize=1024 * 1024) as archive:
                yield archive, reader
            # Read through the gzip trailer for CRC and size verification.
            while decompressed.read(1024 * 1024):
                pass


def valid_member(member):
    name = member.name.removeprefix("./")
    if name != "." and (
        name.startswith("/") or "\\" in name or ".." in name.split("/")
        or not (member.isfile() or member.isdir())
    ):
        raise ValueError(f"Unsafe or unsupported member: {member.name}")
    return name


def window_metadata(name, partition, ordinal):
    match = MEMBER.fullmatch(name)
    if match is None or int(match["partition"]) != partition:
        raise ValueError(f"Unexpected benchmark member {name}")
    magnitude = match["magnitude"] or "FQ"
    flare_class = magnitude[0] if magnitude != "FQ" else magnitude
    target = int(flare_class in {"M", "X"})
    if target != (match["folder"] == "FL"):
        raise ValueError(f"FL/NF disagrees with major-flare class: {name}")
    start = pd.Timestamp(match["start"])
    last = pd.Timestamp(match["last"])
    issue = start + OBSERVATION
    if last != issue - CADENCE:
        raise ValueError(f"Unexpected filename observation span: {name}")
    return dict(window_id=partition * 1_000_000 + ordinal, partition=partition,
                harp=int(match["harp"]), start=start, last=last, issue=issue,
                prediction_end=issue + HORIZON, flare_class=flare_class,
                magnitude=magnitude, target=target, event_id=int(match["event"] or -1),
                verification=match["verification"] or "quiet")


def parse_rows(buffer):
    read = csv.ReadOptions(column_names=COLUMNS, block_size=2 ** 20, use_threads=True)
    parse = csv.ParseOptions(delimiter="\t")
    try:
        table = csv.read_csv(
            buffer, read_options=read, parse_options=parse,
            convert_options=csv.ConvertOptions(column_types=SCHEMA, null_values=NULLS,
                                               strings_can_be_null=True),
        )
        return table, {}
    except pa.ArrowInvalid:
        buffer.seek(0)
        strings = csv.read_csv(
            buffer, read_options=read, parse_options=parse,
            convert_options=csv.ConvertOptions(column_types={n: pa.string() for n in COLUMNS},
                                               null_values=NULLS, strings_can_be_null=True),
        )
        columns, invalid = {}, {}
        for name, kind in SCHEMA.items():
            values = strings[name]
            if pa.types.is_floating(kind):
                parsed = pd.to_numeric(values.to_pandas(), errors="coerce")
                invalid[name] = int(parsed.isna().sum() - values.null_count)
                columns[name] = pa.array(parsed, type=kind, from_pandas=True)
            elif name == "Timestamp":
                columns[name] = pc.cast(values, kind)
            else:
                columns[name] = values
        return pa.table(columns), invalid


def consume_batch(meta, bodies, lengths, audit):
    table, invalid = parse_rows(pa.BufferReader(b"".join(bodies)))
    if table.num_rows != sum(lengths):
        raise ValueError("CSV row counts differ from archive record counts")
    row_window = np.repeat(np.arange(len(meta)), lengths)
    starts = meta.start.to_numpy(dtype="datetime64[s]").astype("int64")
    timestamps = table["Timestamp"].to_numpy().astype("datetime64[s]")
    seconds = timestamps.astype("int64")
    offsets = seconds - starts[row_window]
    slots, remainder = np.divmod(offsets, int(CADENCE.total_seconds()))
    if np.isnat(timestamps).any() or ((slots < 0) | (slots >= SLOTS) | (remainder != 0)).any():
        raise ValueError("Source measurement falls outside the expected observation grid")
    coords = row_window * SLOTS + slots
    _, keep = np.unique(coords, return_index=True)
    audit["duplicate_within_window"] += len(coords) - len(keep)
    audit["missing_cadence_slots"] += len(meta) * SLOTS - len(keep)
    for name in COLUMNS:
        audit[f"null:{name}"] += table[name].null_count - invalid.get(name, 0)
        audit[f"invalid:{name}"] += invalid.get(name, 0)
    values = np.column_stack([table[n].to_numpy() for n in PARAMETERS])
    sentinel = np.isinf(values) | (values == -99999)
    for i, param in enumerate(PARAMETERS):
        audit[f"sentinel:{param}"] += int(sentinel[:, i].sum())
    quality = table["QUALITY"].to_numpy()
    xray_quality = table["XR_QUAL"].to_numpy()
    audit["quality_nonzero"] += int((np.isfinite(quality) & (quality != 0)).sum())
    audit["xray_blackout"] += int((xray_quality == 0).sum())
    trusted = pc.fill_null(pc.equal(pc.utf8_lower(table["IS_TMFI"]), "true"), False).to_numpy()
    audit["untrusted"] += int((~trusted).sum())
    values[~trusted] = np.nan
    values[sentinel] = np.nan
    grid = np.full((len(meta), SLOTS, len(PARAMETERS)), np.nan)
    grid[row_window[keep], slots[keep]] = values[keep]
    features, states = window_features(grid, CADENCE.total_seconds() / 60)
    valid = np.zeros((len(meta), SLOTS), dtype=bool)
    valid[row_window[keep], slots[keep]] = trusted[keep] & np.isfinite(values[keep]).any(axis=1)
    meta["trusted_points"] = valid.sum(axis=1)
    meta["eligible_quality"] = meta.trusted_points >= SETTINGS["min_trusted_points"]
    meta["observed_rows"] = lengths
    meta["window__missing_rate"] = 1.0 - meta["trusted_points"] / SLOTS
    q_grid = np.full((len(meta), SLOTS), np.nan)
    q_grid[row_window[keep], slots[keep]] = quality[keep]
    q_finite = np.isfinite(q_grid)
    q_nonzero = (q_finite & (q_grid != 0)).sum(axis=1)
    q_obs = np.maximum(q_finite.sum(axis=1), 1)
    meta["window__quality_nonzero_rate"] = q_nonzero / q_obs
    spei_valid = pc.fill_null(pc.equal(pc.utf8_lower(table["SPEI"]), "true"), False).to_numpy()
    spei_grid = np.zeros((len(meta), SLOTS), dtype=bool)
    spei_grid[row_window[keep], slots[keep]] = spei_valid[keep]
    meta["spei_valid_rate"] = spei_grid.sum(axis=1) / SLOTS
    hc_raw = table["HC_ANGLE"].to_numpy().astype("float64", copy=True)
    hc_raw[np.isinf(hc_raw) | (hc_raw == -99999)] = np.nan
    hc_grid = np.full((len(meta), SLOTS), np.nan)
    hc_grid[row_window[keep], slots[keep]] = hc_raw[keep]
    with np.errstate(all="ignore"):
        hc_any = np.isfinite(hc_grid).any(axis=1)
        hc_mean = np.full(len(meta), np.nan)
        hc_max = np.full(len(meta), np.nan)
        if hc_any.any():
            hc_mean[hc_any] = np.nanmean(hc_grid[hc_any], axis=1)
            hc_max[hc_any] = np.nanmax(hc_grid[hc_any], axis=1)
    meta["HC_ANGLE__mean"] = hc_mean
    meta["HC_ANGLE__max"] = hc_max
    coverage = np.isfinite(grid).sum(axis=1)
    for i, param in enumerate(PARAMETERS):
        audit[f"clean_missing:{param}"] += int((SLOTS - coverage[:, i]).sum())
    frame = pd.concat([meta, pd.DataFrame(features, columns=FEATURES),
                       pd.DataFrame(states, columns=STATES)], axis=1)
    display_indices = [(p, PARAMETERS.index(p)) for p in DISPLAY_PARAMETERS]
    trace = pa.table({
        "window_id": meta.window_id.to_numpy(dtype="int32")[row_window[keep]],
        "timestamp": timestamps[keep], "trusted": trusted[keep], "quality": quality[keep],
        **{p: values[keep, i].astype("float32") for p, i in display_indices},
    })
    observation_key = (meta.harp.to_numpy(dtype="int64")[row_window] << 32) | seconds
    return frame, trace, observation_key


def verify_hash(stem, reader):
    actual = reader.md5.hexdigest()
    if actual != MD5[stem]:
        raise ValueError(f"Dataverse MD5 mismatch for {stem}: {actual}")
    return {"md5": actual, "sha256": reader.sha256.hexdigest(), "integrity": "Dataverse MD5 and gzip CRC verified"}


def ingest_partition(partition, force=False):
    stem = f"partition{partition}_instances"
    path = find_archive(stem)
    checkpoint = DATA / "metadata" / f"partition{partition}.json"
    feature_path = DATA / "processed" / f"windows_{partition}.parquet"
    trace_path = DATA / "processed" / f"traces_{partition}.parquet"
    if checkpoint.exists() and feature_path.exists() and trace_path.exists() and not force:
        saved = json.loads(checkpoint.read_text(encoding="utf-8"))
        if saved.get("source_mtime_ns") == path.stat().st_mtime_ns and saved.get("settings") == SETTINGS:
            print(f"Partition {partition}: verified checkpoint", flush=True)
            return saved
    audit = Counter()
    names, metadata, bodies, lengths, keys, frames = set(), [], [], [], [], []
    temp = trace_path.with_suffix(".parquet.tmp")
    writer = None

    def flush():
        nonlocal writer
        frame, trace, observation_keys = consume_batch(pd.DataFrame(metadata), bodies, lengths, audit)
        if writer is None:
            writer = pq.ParquetWriter(temp, trace.schema, compression="zstd")
        writer.write_table(trace)
        frames.append(frame)
        keys.append(observation_keys)
        metadata.clear()
        bodies.clear()
        lengths.clear()

    try:
        with archive_stream(path) as (archive, reader):
            for member in archive:
                audit["members"] += 1
                name = valid_member(member)
                if member.isdir():
                    continue
                if name in names:
                    raise ValueError(f"Duplicate archive member {name}")
                names.add(name)
                audit["uncompressed_bytes"] += member.size
                metadata.append(window_metadata(name, partition, len(names)))
                header, _, payload = archive.extractfile(member).read().partition(b"\n")
                if header.rstrip(b"\r").decode().split("\t") != COLUMNS:
                    raise ValueError(f"Schema mismatch for {name}")
                if not payload.endswith(b"\n"):
                    payload += b"\n"
                bodies.append(payload)
                lengths.append(payload.count(b"\n"))
                if len(metadata) >= SETTINGS["batch_windows"]:
                    flush()
                if len(names) % 4000 == 0:
                    print(f"Partition {partition}: {len(names):,} windows", flush=True)
            if metadata:
                flush()
        integrity = verify_hash(stem, reader)
    finally:
        if writer is not None:
            writer.close()
    windows = pd.concat(frames, ignore_index=True)
    key = np.concatenate(keys)
    unique = np.unique(key).size
    audit["raw_rows"] = len(key)
    audit["repeated_harp_timestamp"] = len(key) - unique
    audit["duplicate_windows"] = int(windows.duplicated(["harp", "start"]).sum())
    # A conflicting duplicate would make the supplied labels ambiguous.
    if audit["duplicate_windows"]:
        if windows.groupby(["harp", "start"]).target.nunique().max() > 1:
            raise ValueError("Conflicting labels for the same HARP and observation start")
        windows.loc[windows.duplicated(["harp", "start"]), "eligible_quality"] = False
    windows.to_parquet(feature_path.with_suffix(".parquet.tmp"), index=False)
    feature_path.with_suffix(".parquet.tmp").replace(feature_path)
    temp.replace(trace_path)
    stats = dict(archive=path.name, partition=partition, compressed_bytes=path.stat().st_size,
                 source_mtime_ns=path.stat().st_mtime_ns, settings=SETTINGS,
                 windows=len(windows), positive=int(windows.target.sum()),
                 regions=int(windows.harp.nunique()), first=str(windows.start.min()),
                 last=str(windows["last"].max()), columns=len(COLUMNS),
                 eligible=int(windows.eligible_quality.sum()),
                 eligible_positive=int(windows.loc[windows.eligible_quality, "target"].sum()),
                 class_counts=windows.flare_class.value_counts().to_dict(),
                 rows_per_window=windows.observed_rows.value_counts().sort_index().to_dict(),
                 **audit, **integrity)
    save_json(checkpoint, stats)
    print(f"Partition {partition}: {len(windows):,} windows verified and saved", flush=True)
    return stats


def inspect_supplement(stem, force=False):
    path = find_archive(stem)
    checkpoint = DATA / "metadata" / f"{stem}.json"
    expected = [RESULTS / "tables" / f"{stem}_members.csv"]
    if stem == "addenda":
        expected.append(DATA / "metadata" / "events.parquet")
    if checkpoint.exists() and all(path.is_file() for path in expected) and not force:
        saved = json.loads(checkpoint.read_text(encoding="utf-8"))
        if saved.get("source_mtime_ns") == path.stat().st_mtime_ns:
            return saved
    inventory = []
    with archive_stream(path) as (archive, reader):
        for member in archive:
            name = valid_member(member)
            if not member.isfile():
                continue
            item = dict(member=name, bytes=member.size)
            if name.endswith(".csv"):
                content = archive.extractfile(member)
                line = content.readline().decode("utf-8-sig", errors="replace").rstrip()
                item["header"] = line
                if name == CATALOG:
                    catalog = pd.read_csv(io.BytesIO(content.read()),
                                          names=line.split(","), usecols=[
                                              "flare_id", "start_time", "peak_time", "end_time",
                                              "goes_class", "noaa_active_region", "primary_verified",
                                              "secondary_verified",
                                          ], parse_dates=["start_time", "peak_time", "end_time"])
                    if catalog.flare_id.duplicated().any():
                        raise ValueError("Duplicate flare identifiers in catalog")
                    atomic(DATA / "metadata" / "events.parquet", lambda p: catalog.to_parquet(p, index=False))
                    item["rows"] = len(catalog)
                elif stem == "SWAN":
                    item["rows"] = 0
                    for block in iter(lambda: content.read(1024 * 1024), b""):
                        item["rows"] += block.count(b"\n")
            inventory.append(item)
    integrity = verify_hash(stem, reader)
    stats = dict(archive=path.name, compressed_bytes=path.stat().st_size,
                 source_mtime_ns=path.stat().st_mtime_ns,
                 members=len(inventory), uncompressed_bytes=sum(i["bytes"] for i in inventory),
                 raw_rows=sum(i.get("rows", 0) or 0 for i in inventory), **integrity)
    save_table(f"tables/{stem}_members.csv", pd.DataFrame(inventory))
    save_json(checkpoint, stats)
    print(f"{stem}: {len(inventory):,} files verified", flush=True)
    return stats


def _ingest_partition_worker(args):
    return ingest_partition(*args)


def audit_dataset(force=False):
    workers = min(5, os.cpu_count() or 1)
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            partitions = list(pool.map(_ingest_partition_worker, [(p, force) for p in range(1, 6)]))
    else:
        partitions = [ingest_partition(partition, force) for partition in range(1, 6)]
    supplements = [inspect_supplement(stem, force) for stem in ("SWAN", "addenda")]
    columns = ["archive", "partition", "members", "compressed_bytes", "uncompressed_bytes",
               "raw_rows", "md5", "sha256", "integrity"]
    save_table("tables/dataset_inventory.csv", pd.DataFrame(partitions + supplements)[columns])
    ignore = {"settings", "source_mtime_ns", "class_counts", "rows_per_window"}
    records = [
        {**{k: v for k, v in row.items() if ":" not in k and k not in ignore},
         **{f"class_{k}": v for k, v in row["class_counts"].items()}}
        for row in partitions
    ]
    save_table("tables/partition_statistics.csv", pd.DataFrame(records).fillna({"class_A": 0}))
    quality = [
        {"partition": row["partition"], "column": name, "missing_raw": row.get(f"null:{name}", 0),
         "invalid_type": row.get(f"invalid:{name}", 0),
         "invalid_sentinel": row.get(f"sentinel:{name}", 0),
         "missing_after_quality_mask": row.get(f"clean_missing:{name}")}
        for row in partitions for name in COLUMNS
    ]
    save_table("tables/column_quality.csv", pd.DataFrame(quality))
