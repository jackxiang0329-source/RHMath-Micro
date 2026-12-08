"""字符级因果 Transformer：所有权重随机初始化。"""
from dataclasses import dataclass
import torch
from torch import nn
from torch.nn import functional as F
from .data import VOCAB_SIZE, BOS, EOS, REVERSE, encode

@dataclass
class Config:
    width: int = 320
    heads: int = 5
    layers: int = 8
    context: int = 32

class Block(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.heads = cfg.heads
        self.ln1 = nn.LayerNorm(cfg.width)
        self.qkv = nn.Linear(cfg.width, 3*cfg.width)
        self.out = nn.Linear(cfg.width, cfg.width)
        self.ln2 = nn.LayerNorm(cfg.width)
        self.mlp = nn.Sequential(nn.Linear(cfg.width, 4*cfg.width),
                                 nn.GELU(), nn.Linear(4*cfg.width, cfg.width))

    def forward(self, x):
        b,t,d = x.shape
        q,k,v = self.qkv(self.ln1(x)).reshape(b,t,3,self.heads,d//self.heads).permute(2,0,3,1,4)
        a = F.scaled_dot_product_attention(q,k,v,is_causal=True)
        x = x+self.out(a.transpose(1,2).reshape(b,t,d))
        return x+self.mlp(self.ln2(x))

class Micro(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        if min(cfg.width,cfg.heads,cfg.layers,cfg.context) < 1 or cfg.width % cfg.heads:
            raise ValueError("invalid config")
        self.cfg = cfg
        self.token = nn.Embedding(VOCAB_SIZE,cfg.width)
        self.pos = nn.Embedding(cfg.context,cfg.width)
        self.blocks = nn.Sequential(*(Block(cfg) for _ in range(cfg.layers)))
        self.norm = nn.LayerNorm(cfg.width)
        self.head = nn.Linear(cfg.width,VOCAB_SIZE,bias=False)
        self.head.weight = self.token.weight
        self.apply(self._init)

    @staticmethod
    def _init(module):
        if isinstance(module,(nn.Linear,nn.Embedding)):
            nn.init.normal_(module.weight,std=0.02)
            if getattr(module,"bias",None) is not None:
                nn.init.zeros_(module.bias)

    def forward(self, ids):
        t = ids.size(1)
        if t > self.cfg.context:
            raise ValueError("context exceeded")
        x = self.token(ids)+self.pos(torch.arange(t,device=ids.device))
        return self.head(self.norm(self.blocks(x)))

    @torch.no_grad()
    def answer(self,prompt,max_new=12):
        ids = [BOS]+encode(prompt)
        out = []
        for _ in range(max_new):
            if len(ids)>self.cfg.context:
                return None
            logits = self(torch.tensor([ids],device=self.token.weight.device))
            nxt = int(logits[0,-1].argmax())
            if nxt == EOS:
                return "".join(out)
            if nxt not in REVERSE:
                return None
            out.append(REVERSE[nxt])
            ids.append(nxt)
        return None
