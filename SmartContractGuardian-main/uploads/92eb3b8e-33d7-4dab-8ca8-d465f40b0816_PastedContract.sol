// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract ReadOnlyValue {
    function value() external pure returns (uint256) {
        return 42;
    }
}