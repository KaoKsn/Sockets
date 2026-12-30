"""
Assign the smallest possible subnet for each requirement
"""

import sys
import math

from netfuncs import value_to_ipv4, ipv4_to_value
from netfuncs import get_network


def compute_subnet_mask(cidr: str) -> int:
    prefix = int(cidr)
    if prefix < 0 or prefix > 32:
        raise ValueError("Invalid Prefix")
    return (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF


def get_number_of_hosts(subnet_mask: int) -> int:
    # return max(0, 1 << (32 - prefix) - 2)
    return max(0, (~subnet_mask & 0xFFFFFFFF) + 1 - 2)
    # 2 reserved: network id, directed broadcast.


def get_directed_broadcast(ip: int, subnet_mask: int) -> int:
    # ip | (0xFFFFFFFF >> prefix)
    return (ip | (~subnet_mask)) & 0xFFFFFFFF


def perform_subnetting(addr: str, cidr: str, requirements: list):
    """
    Performs subnetting for a given IP notation and given requirements.

    For example:
        Given block 80.70.56.0/21.
        [500, 500, 250, 250, 50, 50, 50]
    """
    requirements.sort(reverse=True)

    cidr_value = int(cidr)
    if cidr_value < 0 or cidr_value > 32:
        raise ValueError("Invalid CIDR. Subnetting failed.")

    # Validate if the supplied IP is in network addr of the given cidr.
    if ipv4_to_value(addr) & compute_subnet_mask(cidr) != ipv4_to_value(addr):
        raise ValueError("Invalid Network Address")

    print("\nISP Network Information")
    print_subnet_info(ipv4_to_value(addr), compute_subnet_mask(cidr))

    total_ips = 1 << (32 - cidr_value)
    remaining_ips = total_ips

    # Start allocating from the largest requirement.
    current_ip = ipv4_to_value(addr)
    for requirement in requirements:
        # math.log2(requirement + 2) in case requirements contained the required # of hosts.
        bits_required = math.ceil(math.log2(requirement))
        if 32 - bits_required < 0:
            raise ValueError("All requirements can't be satisfied")

        requested_subnet_size = (1 << bits_required) & 0xFFFFFFFF

        if requested_subnet_size > remaining_ips:
            raise ValueError("Can't subnet further as per your requirements")

        prefix = 32 - bits_required

        current_subnet_mask = compute_subnet_mask(str(prefix))
        print_subnet_info(current_ip, current_subnet_mask)

        # Move to the next logical address to continue subnetting.
        current_ip = get_directed_broadcast(current_ip, current_subnet_mask) + 1
        remaining_ips -= requested_subnet_size


def print_subnet_info(ip_value: int, subnet_mask: int):
    network = value_to_ipv4(get_network(ip_value, subnet_mask))
    print(
        "Subnet:",
        network
        + "/"
        + str(32 - math.ceil(math.log2(get_number_of_hosts(subnet_mask)))),
    )
    print("Network:", network)
    print("Subnet Mask:", value_to_ipv4(subnet_mask))
    print("Hosts supported:", get_number_of_hosts(subnet_mask))
    print("Broadcast:", value_to_ipv4(get_directed_broadcast(ip_value, subnet_mask)))
    print()


def main():
    addr_space = input("Address Space: ").strip()
    try:
        requirements = (
            input("Required no of addrs as a space separated list: ").strip().split()
        )
        requirements = [int(requirement) for requirement in requirements]

        addr, cidr = addr_space.split("/")

        perform_subnetting(addr, cidr, requirements)
    except Exception as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
