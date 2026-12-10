"""Past-only, session-boundary safe, lazy temporal windows.

The raw series remains 20 Hz. Evaluation stride controls how often a score
is emitted; it does NOT downsample observations inside each 20-row window.
"""
import numpy as np
import torch
from torch import nn
from torch.utils.data import Dataset

class WindowDataset(Dataset):
    def __init__(self, sessions, names, scaler, window=20, stride=5,
                 sample_per_class_session=None, seed=20261120):
        self.names=list(names)
        self.window=window
        self.stride=stride
        self.session_arrays={}
        self.index=[]
        rng=np.random.default_rng(seed)
        for name in self.names:
            s=sessions[name]
            x=scaler.transform(s.x).astype(np.float32)
            y=s.label
            self.session_arrays[name]=(x,y,s.time)
            ix=np.arange(window-1,len(y),stride,dtype=np.int32)
            if sample_per_class_session is not None:
                selected=[]
                for v in [0,1]:
                    candidates=ix[y[ix]==v]
                    k=min(sample_per_class_session,len(candidates))
                    selected.extend(rng.choice(candidates,size=k,replace=False).tolist())
                ix=np.sort(np.asarray(selected,dtype=np.int32))
            self.index.extend((name,int(i)) for i in ix)
    def __len__(self):return len(self.index)
    def __getitem__(self,k):
        name,i=self.index[k]
        x,y,_=self.session_arrays[name]
        return torch.from_numpy(x[i+1-self.window:i+1]),torch.tensor(float(y[i]),dtype=torch.float32)
    def provenance(self,k):
        name,i=self.index[k]
        return name,float(self.session_arrays[name][2][i]),int(self.session_arrays[name][1][i])

class CausalCNN(nn.Module):
    def __init__(self,num_features=10,channels=16):
        super().__init__()
        self.net=nn.Sequential(
            nn.ConstantPad1d((2,0),0.0),nn.Conv1d(num_features,channels,3),nn.ReLU(),
            nn.ConstantPad1d((2,0),0.0),nn.Conv1d(channels,channels,3),nn.ReLU())
        self.head=nn.Linear(channels,1)
    def forward(self,x):
        z=self.net(x.transpose(1,2))
        return self.head(z[:,:,-1]).squeeze(-1)

class GRUDetector(nn.Module):
    def __init__(self,num_features=10,hidden=24):
        super().__init__()
        self.rnn=nn.GRU(input_size=num_features,hidden_size=hidden,batch_first=True)
        self.head=nn.Linear(hidden,1)
    def forward(self,x):
        y,_=self.rnn(x)
        return self.head(y[:,-1,:]).squeeze(-1)
