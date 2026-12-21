"""Minimal torch_scatter replacement (no Windows/Blackwell wheel exists): only segment_csr, which Sonata uses."""
import torch


def segment_csr(src, indptr, reduce="sum"):
    lengths = (indptr[1:] - indptr[:-1])
    red = {"add": "sum", "sum": "sum", "mean": "mean", "max": "max", "min": "min"}[reduce]
    return torch.segment_reduce(src, red, lengths=lengths, axis=0, unsafe=True)


if __name__ == "__main__":   # self-check
    x = torch.arange(10.).view(5, 2); p = torch.tensor([0, 2, 5])
    assert torch.allclose(segment_csr(x, p, "mean"), torch.stack([x[:2].mean(0), x[2:].mean(0)]))
    assert torch.allclose(segment_csr(x, p, "max"), torch.stack([x[:2].max(0).values, x[2:].max(0).values]))
    print("ok")
