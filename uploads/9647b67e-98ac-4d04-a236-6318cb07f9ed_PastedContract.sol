// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract WeakRandomnessVulnerable {
    uint256 public lastNumber;

    function generateNumber() external returns (uint256) {
        uint256 number = uint256(
            keccak256(
                abi.encodePacked(
                    block.timestamp,
                    block.prevrandao,
                    msg.sender
                )
            )
        ) % 100;

        lastNumber = number;
        return number;
    }
}