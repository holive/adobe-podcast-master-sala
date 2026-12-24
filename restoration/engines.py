"""CPU inference adapters. Fetch weights only via the explicit setup step."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import sys
from unittest.mock import patch

import numpy as np

# Pin upstream revisions and validate downloaded data before deserialization.
WEIGHTS = {
    'clearvoice': (
        'alibabasglab/MossFormer2_SE_48K/resolve/eff8c97925c8bec812af707814b3e5d777fd4503/last_best_checkpoint.pt',
        'moss.pt', '03692b9f773bbd6bb43b9c5a41f96b1e28affd66e13796b7bec66ad3d8b227c6'),
    'resemble': (
        'ResembleAI/resemble-enhance/resolve/4e3510ce4a8391159f665903544c5150bee7b2cb/'
        'enhancer_stage2/ds/G/default/mp_rank_00_model_states.pt',
        'res.pt', 'f9d035f318de3e6d919bc70cf7ad7d32b4fe92ec5cbe0b30029a27f5db07d9d6'),
}


def verify(path, digest):
    checksum = sha256()
    with path.open('rb') as file:
        for block in iter(lambda: file.read(1024 * 1024), b''):
            checksum.update(block)
    if checksum.hexdigest() != digest:
        raise ValueError(f'Checkpoint checksum mismatch: {path}')


def state(name, folder):
    import torch

    _, filename, digest = WEIGHTS[name]
    path = Path(folder) / filename
    verify(path, digest)
    return torch.load(path, map_location='cpu', weights_only=True, mmap=True)


class ClearVoice:
    rate = 48000

    def __init__(self, folder):
        import clearvoice
        import yaml
        from clearvoice.models.mossformer2_se.mossformer2_se_wrapper import MossFormer2_SE_48K
        from clearvoice.utils.decode import decode_one_audio_mossformer2_se_48k

        config = Path(clearvoice.__file__).parent / 'config/inference/MossFormer2_SE_48K.yaml'
        self.args = SimpleNamespace(**yaml.safe_load(config.read_text()))
        self.net = MossFormer2_SE_48K(self.args).model
        self.net.load_state_dict(state('clearvoice', folder), strict=True)
        self.net.eval()
        self.decode = decode_one_audio_mossformer2_se_48k

    def __call__(self, x):
        # Use the short-input path. The driver provides context at both edges.
        n = len(x)
        if n < self.rate:
            x = np.pad(x, (0, self.rate - n))
        return self.decode(self.net, 'cpu', .45 * x[None, :], self.args)[:n]


@contextmanager
def resemble(folder):
    """Keep Resemble's inference code independent of training-only DeepSpeed."""
    from resemble_enhance.denoiser.denoiser import Denoiser, HParams as DenoiserHP
    from resemble_enhance.inference import inference_chunk, remove_weight_norm_recursively
    import torch

    # Version 0.0.1 imports the trainer for two classes and a plotting callback.
    # Bind their inference equivalents only for the lifetime of this context.
    imports = {
        'resemble_enhance.denoiser.train': SimpleNamespace(Denoiser=Denoiser, HParams=DenoiserHP),
        'resemble_enhance.utils.distributed': SimpleNamespace(global_leader_only=lambda f: f),
        'resemble_enhance.utils.train_loop': SimpleNamespace(TrainLoop=SimpleNamespace(get_running_loop=lambda: None)),
    }
    with patch.dict(sys.modules, imports):
        from resemble_enhance.enhancer.enhancer import Enhancer, HParams

        torch.manual_seed(7)
        model = Enhancer(HParams(lcfm_training_mode='cfm', lcfm_z_scale=6, gan_training_start_step=None))
        model.load_state_dict(state('resemble', folder)['module'], strict=True)
        model.eval()
        remove_weight_norm_recursively(model)
        model.configurate_(nfe=32, solver='midpoint', lambd=.5, tau=.5)

        def process(x):
            n = len(x)
            padded = np.pad(x, (0, max(0, 44100 - n)))
            return inference_chunk(model, torch.from_numpy(padded), 44100, 'cpu').numpy()[:n]

        process.rate = 44100
        yield process


@contextmanager
def engine(name, folder):
    if name == 'profile':
        from .profile import AdaptiveEQ
        yield AdaptiveEQ()
        return
    import torch
    torch.set_num_threads(4)
    if name == 'clearvoice':
        net = ClearVoice(folder)
        with torch.inference_mode():
            yield net
    elif name == 'resemble':
        with resemble(folder) as net:
            yield net
    else:
        raise ValueError(name)
