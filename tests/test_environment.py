"""Guards the scientific stack the model depends on.

JAX/NumPyro wheels lag behind new Python releases, so a broken install shows up
here instead of halfway through a model fit.
"""

import jax.numpy as jnp
import numpyro
import numpyro.distributions as dist
from jax import random
from numpyro.infer import MCMC, NUTS

import tender_model


def test_package_imports():
    assert tender_model.__version__


def test_numpyro_recovers_a_known_mean():
    data = jnp.full(50, 2.0) + random.normal(random.PRNGKey(0), (50,)) * 0.1

    def model(y):
        mu = numpyro.sample("mu", dist.Normal(0.0, 10.0))
        numpyro.sample("y", dist.Normal(mu, 0.1), obs=y)

    mcmc = MCMC(NUTS(model), num_warmup=200, num_samples=200, progress_bar=False)
    mcmc.run(random.PRNGKey(1), data)
    assert abs(float(mcmc.get_samples()["mu"].mean()) - 2.0) < 0.05
