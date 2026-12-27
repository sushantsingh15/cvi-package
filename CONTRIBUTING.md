# How to contribute

Thank you for your interest in this package. All help is welcome, from fixing a typo to adding a new feature.

## Report a problem or ask a question

[Open an issue](https://github.com/sushantsingh15/cvi-package/issues) and include:

- What you did, with a small example if you can
- What you expected, and what happened instead
- Your Python version and the package version

Please do not share private data in an issue.

## Change the code

1. Open an issue first if the change is large, so we can agree on it.
2. Copy (fork) the repository and make a new branch.
3. Install the package with its test tools:

   ```bash
   pip install -e ".[test]"
   ```

4. Make your change, and add a test for it.
5. Run the tests:

   ```bash
   pytest
   ```

6. Add a line to `CHANGELOG.md` and open a pull request.

## Changes to the scoring

The default scoring follows Singh and Vedwan (2015), https://doi.org/10.1007/s11069-014-1402-2. If your change gives different scores, please explain why and name your source. New methods should be an option, and should not change the default.

Please be kind and respectful to everyone who takes part.
