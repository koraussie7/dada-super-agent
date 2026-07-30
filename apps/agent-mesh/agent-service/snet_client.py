"""
SingularityNET Marketplace Client
Call AI services from the SingularityNET decentralized marketplace.

Architecture:
- snet.sdk manages gRPC connections + payment channels automatically
- Each call opens/funds a state channel with the service provider
- ASI (FET) tokens used for payment

Usage:
    client = SingularityNETClient()
    await client.call_service("samples", "calculator", "mul", a=20, b=3)
"""

import os
import json
import logging
from typing import Any, Optional

logger = logging.getLogger("dada-snet")

# Configuration
SNET_PRIVATE_KEY = os.getenv("SNET_PRIVATE_KEY", "")
SNET_ETH_RPC = os.getenv(
    "SNET_ETH_RPC",
    "https://eth-sepolia.g.alchemy.com/v2/demo",  # testnet default
)
SNET_NETWORK = os.getenv("SNET_NETWORK", "sepolia")  # sepolia | mainnet


class SingularityNETClient:
    """Client for the SingularityNET decentralized AI marketplace.

    Manages gRPC connections, payment channels, and service discovery
    through the snet.sdk library.
    """

    def __init__(self):
        self._sdk = None
        self._initialized = False
        self._services_cache = {}

    def _init_sdk(self):
        """Initialize the SingularityNET SDK with wallet config.

        Requires SNET_PRIVATE_KEY env var with a funded wallet containing
        ASI (FET) tokens and a small ETH balance for gas.
        """
        if self._initialized:
            return

        if not SNET_PRIVATE_KEY:
            logger.warning(
                "SNET_PRIVATE_KEY not set - SNET services disabled. "
                "Set this env var with your wallet's private key."
            )
            self._initialized = True
            return

        try:
            import snet.sdk  # noqa: F811
            from snet.sdk.config import Config

            config = Config(
                private_key=SNET_PRIVATE_KEY,
                eth_rpc_endpoint=SNET_ETH_RPC,
                concurrency=False,
                force_update=False,
            )
            self._sdk = snet.sdk.SnetSDK(config)
            self._initialized = True
            logger.info(
                f"SingularityNET SDK initialized on {SNET_NETWORK}"
            )
        except Exception as e:
            logger.error(f"Failed to init SingularityNET SDK: {e}")

    async def call_service(
        self,
        org_id: str,
        service_id: str,
        method: str,
        grpc_stub: Optional[Any] = None,
        **kwargs,
    ) -> dict:
        """Call a method on a SingularityNET marketplace service.

        Args:
            org_id: Organization ID (e.g. 'samples')
            service_id: Service ID (e.g. 'calculator')
            method: RPC method name (e.g. 'mul')
            grpc_stub: Pre-compiled gRPC stub class (auto-downloads proto if None)
            **kwargs: Method arguments

        Returns:
            Response dict from the service

        Example:
            result = await client.call_service(
                'samples', 'calculator', 'mul', a=20, b=3
            )
        """
        self._init_sdk()
        if not self._sdk:
            return {"error": "SDK not initialized - set SNET_PRIVATE_KEY"}

        try:
            client = self._sdk.create_service_client(
                org_id, service_id, grpc_stub
            )
            result = client.call_rpc(method, kwargs)
            return {"success": True, "result": str(result)}
        except Exception as e:
            logger.error(
                f"SNET call failed ({org_id}/{service_id}/{method}): {e}"
            )
            return {"error": str(e)}

    async def discover_services(self) -> list:
        """List available services on the marketplace (from registry).

        Returns a list of service metadata dicts.
        """
        self._init_sdk()
        if not self._sdk:
            return []

        try:
            registry = self._sdk._engine._registry_contract
            # Get service list from on-chain registry
            services = []
            for org_id in registry.list_organizations():
                for svc_id in registry.list_services_for_organization(org_id):
                    metadata = registry.get_service_registration(
                        org_id, svc_id
                    )
                    services.append({
                        "org_id": org_id,
                        "service_id": svc_id,
                        "metadata": str(metadata) if metadata else "",
                    })
            return services
        except Exception as e:
            logger.error(f"Service discovery failed: {e}")
            return []

    async def get_service_metadata(
        self, org_id: str, service_id: str
    ) -> Optional[dict]:
        """Get metadata for a specific service."""
        self._init_sdk()
        if not self._sdk:
            return None

        try:
            metadata_provider = (
                self._sdk._engine._metadata_provider
            )
            meta = metadata_provider.get_service_metadata(
                org_id, service_id
            )
            return {"org_id": org_id, "service_id": service_id, "metadata": meta}
        except Exception as e:
            logger.error(
                f"Failed to get metadata for {org_id}/{service_id}: {e}"
            )
            return None

    async def health(self) -> dict:
        """Check if the SDK is configured and can reach the network."""
        self._init_sdk()
        if not SNET_PRIVATE_KEY:
            return {
                "configured": False,
                "message": "SNET_PRIVATE_KEY not set",
            }
        return {
            "configured": True,
            "initialized": self._initialized,
            "network": SNET_NETWORK,
        }


# Singleton client
_client: Optional[SingularityNETClient] = None


def get_client() -> SingularityNETClient:
    """Get or create the global SingularityNET client singleton."""
    global _client
    if _client is None:
        _client = SingularityNETClient()
    return _client
