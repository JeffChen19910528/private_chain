// SPDX-License-Identifier: MIT
pragma solidity 0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// @notice Standard fixed-supply token. The deliberately broken variant used
/// for attack demos lives in lab/VulnerableERC20.sol.
contract ERC20Token is ERC20 {
    constructor() ERC20("Private Chain Token", "PCT") {
        _mint(msg.sender, 100 * 10 ** decimals());
    }
}
