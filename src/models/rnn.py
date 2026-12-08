"""The recurrent forecaster: one class for vanilla RNN, LSTM and GRU.       YOU write the # TODO lines.

    input  x      (batch, 48, 25)   48 hours, 25 features per hour (scaled)
    recurrent layer reads the 48 hours in order and keeps a hidden state (size `hidden`)
    linear "head" maps the LAST hidden state to the 24 forecasts
    output        (batch, 24)

The only difference between the three models is the recurrent layer:
    nn.RNN   plain hidden state             (forgets quickly: vanishing gradients)
    nn.LSTM  hidden state + cell state, with input/forget/output gates
    nn.GRU   one hidden state with update/reset gates (fewer weights than LSTM)
PyTorch gives all three the same interface, so one class covers them.

Check your work:   python src/models/rnn.py      -> prints "rnn.py: all checks passed"
"""
import torch
from torch import nn

CELLS = {"rnn": nn.RNN, "lstm": nn.LSTM, "gru": nn.GRU}


class Forecaster(nn.Module):
    def __init__(self, n_features, cell="lstm", hidden=64, layers=1, dropout=0.0, horizon=24):
        super().__init__()
        recurrent = CELLS[cell]
        # TODO: create the recurrent layer and store it as self.rnn
        #   recurrent(input_size=..., hidden_size=..., num_layers=..., batch_first=True,
        #             dropout=dropout if layers > 1 else 0.0)
        self.rnn = recurrent(input_size=n_features, hidden_size=hidden, num_layers=layers, batch_first=True,
                     dropout=dropout if layers > 1 else 0.0)
        #   batch_first=True means x is (batch, time, features), which is how our windows are stored.
        # TODO: create the head: self.head = nn.Linear(<hidden size>, <number of outputs>)
        self.head = nn.Linear(hidden, horizon)

    def forward(self, x):
        # TODO (about 3 lines):
        #   1. output, _ = self.rnn(x)      output: (batch, 48, hidden), one hidden state per hour
        #      (the "_" is the final state; for an LSTM it's a pair (h, c), so we ignore it)
        #   2. last = output[:, -1, :]      the hidden state after reading hour t -> (batch, hidden)
        #   3. return self.head(last)       -> (batch, 24)
        output, _ = self.rnn(x)
        last = output[:, -1, :]
        return self.head(last)


if __name__ == "__main__":
    x = torch.randn(8, 48, 25)
    for cell in CELLS:
        model = Forecaster(n_features=25, cell=cell, hidden=16)
        out = model(x)
        assert out.shape == (8, 24), f"{cell}: output should be (8, 24), got {tuple(out.shape)}"
        print(f"  {cell:4s} ok, {sum(p.numel() for p in model.parameters()):,} weights")
    print("rnn.py: all checks passed")
